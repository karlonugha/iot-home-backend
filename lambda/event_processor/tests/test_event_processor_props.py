"""Property-based tests for the Event Processor Lambda.

Uses Hypothesis for input generation and moto for AWS service mocking.
"""

import json
import os

import boto3
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from moto import mock_aws

from shared.models import DEVICE_TYPES, DEVICE_TYPE_PROPERTIES

# ── Hypothesis strategies ────────────────────────────────────────────────────

device_type_st = st.sampled_from(DEVICE_TYPES)
device_id_st = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="_-"),
    min_size=1,
    max_size=20,
)
room_id_st = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="_-"),
    min_size=1,
    max_size=20,
)


def _state_for_type(device_type):
    """Return a Hypothesis strategy that generates a valid state dict for *device_type*."""
    base = st.fixed_dictionaries({"on": st.booleans()})

    type_props = DEVICE_TYPE_PROPERTIES.get(device_type, [])
    extras = {}
    if "brightness" in type_props:
        extras["brightness"] = st.integers(min_value=10, max_value=100)
    if "color" in type_props:
        extras["color"] = st.from_regex(r"#[0-9a-f]{6}", fullmatch=True)
    if "temp" in type_props:
        extras["temp"] = st.integers(min_value=16, max_value=30)
    if "locked" in type_props:
        extras["locked"] = st.booleans()
    if "open" in type_props:
        extras["open"] = st.booleans()
    if "speed" in type_props:
        extras["speed"] = st.integers(min_value=1, max_value=3)

    if extras:
        return st.fixed_dictionaries({**{"on": st.booleans()}, **extras})
    return base


@st.composite
def telemetry_payload(draw):
    """Generate a random valid telemetry payload."""
    dtype = draw(device_type_st)
    state = draw(_state_for_type(dtype))
    return {
        "deviceId": draw(device_id_st),
        "roomId": draw(room_id_st),
        "type": dtype,
        "timestamp": draw(st.integers(min_value=0, max_value=2_000_000_000_000)),
        "state": state,
    }


# ── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _aws_env(monkeypatch):
    """Set required environment variables and mock AWS services."""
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


# ── Property 1: Telemetry persistence preserves reported state ───────────────


@given(payload=telemetry_payload())
@settings(max_examples=100, deadline=None)
def test_telemetry_persistence_preserves_state(payload):
    """**Validates: Requirements 1.3, 1.4**

    For any valid telemetry message, after the Event Processor processes it,
    the DynamoDB record for that deviceId SHALL contain all fields from the
    telemetry state object.
    """
    import importlib

    with mock_aws():
        _create_tables()

        import event_processor.handler as ep_mod

        importlib.reload(ep_mod)

        ep_mod.handler(payload, None)

        # Read back the persisted item
        ddb = boto3.resource("dynamodb", region_name="us-east-1")
        table = ddb.Table("DeviceTable")
        response = table.get_item(Key={"deviceId": payload["deviceId"]})
        item = response["Item"]

        # Verify top-level fields
        assert item["deviceId"] == payload["deviceId"]
        assert item["roomId"] == payload["roomId"]
        assert item["type"] == payload["type"]
        assert "lastUpdated" in item

        # Verify every state property is persisted
        for key, value in payload["state"].items():
            assert key in item, f"State key '{key}' missing from DynamoDB item"
            assert item[key] == value, (
                f"State key '{key}': expected {value}, got {item[key]}"
            )


# ── Property 5: WebSocket broadcast completeness ────────────────────────────

connection_id_st = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="_-="),
    min_size=1,
    max_size=30,
)


@given(
    connection_ids=st.lists(connection_id_st, min_size=1, max_size=10, unique=True),
    payload=telemetry_payload(),
)
@settings(max_examples=100, deadline=None)
def test_broadcast_sends_to_every_connection(connection_ids, payload):
    """**Validates: Requirements 4.4**

    For any non-empty set of active connection IDs and any device state update,
    the broadcast logic SHALL attempt to send the update to every connection ID
    exactly once.
    """
    from unittest.mock import MagicMock, patch
    import importlib

    with mock_aws():
        ddb = _create_tables()

        # Seed connection table
        conn_table = ddb.Table("ConnectionTable")
        for cid in connection_ids:
            conn_table.put_item(Item={"connectionId": cid, "connectedAt": 1000})

        import event_processor.handler as ep_mod
        importlib.reload(ep_mod)

        # Mock the API Gateway Management API client
        mock_apigw = MagicMock()
        mock_apigw.exceptions.GoneException = type("GoneException", (Exception,), {})

        with patch.object(boto3, "client", return_value=mock_apigw):
            ep_mod.handler(payload, None)

        # Collect all connection IDs that received a post_to_connection call
        posted_ids = [
            c.kwargs["ConnectionId"] if "ConnectionId" in c.kwargs else c.args[0]
            for c in mock_apigw.post_to_connection.call_args_list
        ]

        # Every connection should be called exactly once
        assert sorted(posted_ids) == sorted(connection_ids), (
            f"Expected broadcasts to {sorted(connection_ids)}, got {sorted(posted_ids)}"
        )
