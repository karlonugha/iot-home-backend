"""Unit tests for the Command Lambda handler.

Covers:
- GET /devices returns grouped device data with room names
- GET /devices/{id} returns 404 for missing device
- POST /devices/{id}/command returns 400 for invalid body
- POST /devices/{id}/command returns 502 on IoT publish failure
- Correct MQTT topic is used for command publish
"""

import importlib
import json
import os
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws


# ── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _aws_env(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SECURITY_TOKEN", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("DEVICE_TABLE_NAME", "DeviceTable")
    monkeypatch.setenv("IOT_ENDPOINT", "https://fake-iot.amazonaws.com")


def _create_device_table():
    """Create a mocked DynamoDB Device table and return the resource."""
    ddb = boto3.resource("dynamodb", region_name="us-east-1")
    ddb.create_table(
        TableName="DeviceTable",
        KeySchema=[{"AttributeName": "deviceId", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "deviceId", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    return ddb


def _seed_devices(ddb):
    """Insert sample devices into the mocked DeviceTable."""
    table = ddb.Table("DeviceTable")
    table.put_item(
        Item={
            "deviceId": "l1",
            "roomId": "living",
            "name": "Main Light",
            "type": "light",
            "on": True,
            "brightness": 80,
            "color": "#ffd700",
            "lastUpdated": 1700000000000,
        }
    )
    table.put_item(
        Item={
            "deviceId": "l2",
            "roomId": "living",
            "name": "Smart TV",
            "type": "tv",
            "on": False,
            "lastUpdated": 1700000000000,
        }
    )
    table.put_item(
        Item={
            "deviceId": "b1",
            "roomId": "bedroom",
            "name": "Bedroom Light",
            "type": "light",
            "on": False,
            "brightness": 50,
            "color": "#ffffff",
            "lastUpdated": 1700000000000,
        }
    )
    return table


def _apigw_event(method, path, path_params=None, body=None):
    """Build a minimal API Gateway proxy event."""
    return {
        "httpMethod": method,
        "path": path,
        "pathParameters": path_params,
        "body": json.dumps(body) if body is not None else None,
    }


# ── Test: GET /devices returns grouped device data ───────────────────────────


def test_get_all_devices_returns_grouped_data():
    """GET /devices should return devices grouped by room with room names."""
    with mock_aws():
        ddb = _create_device_table()
        _seed_devices(ddb)

        # Mock iot-data client to avoid real AWS calls during module load
        mock_iot = MagicMock()
        with patch("boto3.client", return_value=mock_iot):
            import command_handler.handler as cmd_mod
            importlib.reload(cmd_mod)

        event = _apigw_event("GET", "/devices")
        result = cmd_mod.handler(event, None)

        assert result["statusCode"] == 200
        body = json.loads(result["body"])
        assert "rooms" in body

        rooms_by_id = {r["roomId"]: r for r in body["rooms"]}

        # Living room should have 2 devices
        assert "living" in rooms_by_id
        assert rooms_by_id["living"]["name"] == "Living Room"
        assert len(rooms_by_id["living"]["devices"]) == 2

        # Bedroom should have 1 device
        assert "bedroom" in rooms_by_id
        assert rooms_by_id["bedroom"]["name"] == "Bedroom"
        assert len(rooms_by_id["bedroom"]["devices"]) == 1

        # CORS headers present
        assert result["headers"]["Access-Control-Allow-Origin"] == "*"


# ── Test: GET /devices/{id} returns 404 for missing device ───────────────────


def test_get_device_returns_404_for_missing():
    """GET /devices/{deviceId} should return 404 when device does not exist."""
    with mock_aws():
        _create_device_table()

        mock_iot = MagicMock()
        with patch("boto3.client", return_value=mock_iot):
            import command_handler.handler as cmd_mod
            importlib.reload(cmd_mod)

        event = _apigw_event(
            "GET",
            "/devices/nonexistent",
            path_params={"deviceId": "nonexistent"},
        )
        result = cmd_mod.handler(event, None)

        assert result["statusCode"] == 404
        body = json.loads(result["body"])
        assert body["error"] == "Device not found"
        assert body["deviceId"] == "nonexistent"
        assert result["headers"]["Access-Control-Allow-Origin"] == "*"


# ── Test: POST /devices/{id}/command returns 400 for invalid body ────────────


@pytest.mark.parametrize(
    "body_input,description",
    [
        (None, "null body"),
        ("not json", "unparseable string"),
        (json.dumps({}), "empty object"),
        (json.dumps({"command": "setState"}), "missing params"),
        (json.dumps({"params": {"on": True}}), "missing command"),
    ],
)
def test_post_command_returns_400_for_invalid_body(body_input, description):
    """POST /devices/{id}/command should return 400 when body is invalid."""
    with mock_aws():
        _create_device_table()

        mock_iot = MagicMock()
        with patch("boto3.client", return_value=mock_iot):
            import command_handler.handler as cmd_mod
            importlib.reload(cmd_mod)

        event = {
            "httpMethod": "POST",
            "path": "/devices/l1/command",
            "pathParameters": {"deviceId": "l1"},
            "body": body_input,
        }
        result = cmd_mod.handler(event, None)

        assert result["statusCode"] == 400, f"Expected 400 for {description}"
        body = json.loads(result["body"])
        assert body["error"] == "Invalid request"
        assert "command and params are required" in body["details"]


# ── Test: POST /devices/{id}/command returns 502 on IoT publish failure ──────


def test_post_command_returns_502_on_iot_failure():
    """POST /devices/{id}/command should return 502 when IoT publish fails."""
    with mock_aws():
        _create_device_table()

        mock_iot = MagicMock()
        mock_iot.publish.side_effect = ClientError(
            {"Error": {"Code": "InternalFailureException", "Message": "IoT down"}},
            "Publish",
        )
        with patch("boto3.client", return_value=mock_iot):
            import command_handler.handler as cmd_mod
            importlib.reload(cmd_mod)

        # Patch the module-level iot_client so the handler uses our mock
        cmd_mod.iot_client = mock_iot

        event = _apigw_event(
            "POST",
            "/devices/l1/command",
            path_params={"deviceId": "l1"},
            body={"command": "setState", "params": {"on": True}},
        )
        result = cmd_mod.handler(event, None)

        assert result["statusCode"] == 502
        body = json.loads(result["body"])
        assert body["error"] == "Failed to publish command"
        assert result["headers"]["Access-Control-Allow-Origin"] == "*"


# ── Test: Correct MQTT topic is used for command publish ─────────────────────


def test_correct_mqtt_topic_used_for_publish():
    """POST /devices/{id}/command should publish to home/devices/{id}/command."""
    with mock_aws():
        _create_device_table()

        mock_iot = MagicMock()
        mock_iot.publish.return_value = {}
        with patch("boto3.client", return_value=mock_iot):
            import command_handler.handler as cmd_mod
            importlib.reload(cmd_mod)

        # Patch the module-level iot_client so the handler uses our mock
        cmd_mod.iot_client = mock_iot

        event = _apigw_event(
            "POST",
            "/devices/l1/command",
            path_params={"deviceId": "l1"},
            body={"command": "setState", "params": {"on": True, "brightness": 90}},
        )
        result = cmd_mod.handler(event, None)

        assert result["statusCode"] == 200

        # Verify the publish call used the correct topic
        mock_iot.publish.assert_called_once()
        call_kwargs = mock_iot.publish.call_args[1]
        assert call_kwargs["topic"] == "home/devices/l1/command"

        # Verify the payload contains the command and params
        published_payload = json.loads(call_kwargs["payload"])
        assert published_payload["command"] == "setState"
        assert published_payload["params"]["on"] is True
        assert published_payload["params"]["brightness"] == 90
