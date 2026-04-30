"""Unit tests for the Event Processor Lambda handler.

Covers:
- Invalid payload rejection
- DynamoDB put_item with correct attributes
- GoneException triggers connection cleanup
- Broadcast continues after individual connection errors
"""

import importlib
import json
import os
from unittest.mock import MagicMock, patch

import boto3
import pytest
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
    monkeypatch.setenv("CONNECTION_TABLE_NAME", "ConnectionTable")
    monkeypatch.setenv("WEBSOCKET_ENDPOINT", "https://fake.execute-api.us-east-1.amazonaws.com/prod")


def _create_tables():
    """Create mocked DynamoDB tables and return the resource."""
    ddb = boto3.resource("dynamodb", region_name="us-east-1")
    ddb.create_table(
        TableName="DeviceTable",
        KeySchema=[{"AttributeName": "deviceId", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "deviceId", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    ddb.create_table(
        TableName="ConnectionTable",
        KeySchema=[{"AttributeName": "connectionId", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "connectionId", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    return ddb


VALID_PAYLOAD = {
    "deviceId": "l1",
    "roomId": "living",
    "type": "light",
    "timestamp": 1700000000000,
    "state": {"on": True, "brightness": 80, "color": "#ffd700"},
}


# ── Test: Invalid payload rejection ──────────────────────────────────────────


@pytest.mark.parametrize(
    "payload,description",
    [
        ({}, "empty payload"),
        ({"deviceId": "l1"}, "missing most fields"),
        ({"deviceId": "l1", "roomId": "living", "type": "light", "timestamp": 1}, "missing state"),
        (
            {"deviceId": "l1", "roomId": "living", "type": "light", "timestamp": 1, "state": "bad"},
            "state is not a dict",
        ),
        (
            {"deviceId": "l1", "roomId": "living", "type": "invalid", "timestamp": 1, "state": {}},
            "invalid device type",
        ),
    ],
)
def test_invalid_payload_rejected(payload, description):
    """Invalid payloads should be rejected without writing to DynamoDB."""
    with mock_aws():
        ddb = _create_tables()
        import event_processor.handler as ep_mod
        importlib.reload(ep_mod)

        result = ep_mod.handler(payload, None)

        assert result["statusCode"] == 400

        # Verify nothing was written to DeviceTable
        table = ddb.Table("DeviceTable")
        items = table.scan()["Items"]
        assert len(items) == 0, f"Expected no items for {description}, got {len(items)}"


# ── Test: DynamoDB put_item with correct attributes ──────────────────────────


def test_put_item_stores_correct_attributes():
    """Handler should persist all telemetry fields plus lastUpdated to DynamoDB."""
    with mock_aws():
        ddb = _create_tables()
        import event_processor.handler as ep_mod
        importlib.reload(ep_mod)

        ep_mod.handler(VALID_PAYLOAD, None)

        table = ddb.Table("DeviceTable")
        response = table.get_item(Key={"deviceId": "l1"})
        item = response["Item"]

        assert item["deviceId"] == "l1"
        assert item["roomId"] == "living"
        assert item["type"] == "light"
        assert item["on"] is True
        assert item["brightness"] == 80
        assert item["color"] == "#ffd700"
        assert "lastUpdated" in item


# ── Test: GoneException triggers connection cleanup ──────────────────────────


def test_gone_exception_removes_stale_connection():
    """When post_to_connection raises GoneException, the connection should be deleted."""
    with mock_aws():
        ddb = _create_tables()
        conn_table = ddb.Table("ConnectionTable")
        conn_table.put_item(Item={"connectionId": "stale-conn-1", "connectedAt": 1000})

        import event_processor.handler as ep_mod
        importlib.reload(ep_mod)

        mock_apigw = MagicMock()
        gone_exc = type("GoneException", (Exception,), {})
        mock_apigw.exceptions.GoneException = gone_exc
        mock_apigw.post_to_connection.side_effect = gone_exc("Connection gone")

        with patch.object(boto3, "client", return_value=mock_apigw):
            ep_mod.handler(VALID_PAYLOAD, None)

        # Verify the stale connection was removed
        items = conn_table.scan()["Items"]
        assert len(items) == 0, "Stale connection should have been deleted"


# ── Test: Broadcast continues after individual connection errors ─────────────


def test_broadcast_continues_after_client_error():
    """If one connection fails with a non-Gone error, broadcast should continue to others."""
    from botocore.exceptions import ClientError

    with mock_aws():
        ddb = _create_tables()
        conn_table = ddb.Table("ConnectionTable")
        conn_table.put_item(Item={"connectionId": "conn-ok", "connectedAt": 1000})
        conn_table.put_item(Item={"connectionId": "conn-fail", "connectedAt": 1001})

        import event_processor.handler as ep_mod
        importlib.reload(ep_mod)

        mock_apigw = MagicMock()
        mock_apigw.exceptions.GoneException = type("GoneException", (Exception,), {})

        def side_effect(**kwargs):
            if kwargs.get("ConnectionId") == "conn-fail":
                raise ClientError(
                    {"Error": {"Code": "InternalServerError", "Message": "oops"}},
                    "PostToConnection",
                )

        mock_apigw.post_to_connection.side_effect = side_effect

        with patch.object(boto3, "client", return_value=mock_apigw):
            result = ep_mod.handler(VALID_PAYLOAD, None)

        # Handler should still succeed
        assert result["statusCode"] == 200

        # Both connections should still be called
        assert mock_apigw.post_to_connection.call_count == 2

        # Neither connection should be deleted (non-Gone errors don't trigger cleanup)
        items = conn_table.scan()["Items"]
        assert len(items) == 2
