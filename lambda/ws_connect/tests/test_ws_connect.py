"""Unit tests for the WebSocket $connect Lambda handler.

Covers:
- Connect handler stores connectionId with connectedAt timestamp
- Returns statusCode 200
"""

import importlib
import os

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
    monkeypatch.setenv("CONNECTION_TABLE_NAME", "ConnectionTable")


def _create_connection_table():
    """Create the mocked Connection_Table and return the DynamoDB resource."""
    ddb = boto3.resource("dynamodb", region_name="us-east-1")
    ddb.create_table(
        TableName="ConnectionTable",
        KeySchema=[{"AttributeName": "connectionId", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "connectionId", "AttributeType": "S"}
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    return ddb


def _make_connect_event(connection_id):
    """Build a minimal WebSocket $connect event."""
    return {"requestContext": {"connectionId": connection_id}}


# ── Tests ────────────────────────────────────────────────────────────────────


def test_connect_stores_connection_id():
    """Connect handler should store the connectionId in the Connection_Table."""
    with mock_aws():
        ddb = _create_connection_table()
        import ws_connect.handler as ws_mod

        importlib.reload(ws_mod)

        result = ws_mod.handler(_make_connect_event("conn-abc-123"), None)

        assert result == {"statusCode": 200}

        table = ddb.Table("ConnectionTable")
        response = table.get_item(Key={"connectionId": "conn-abc-123"})
        item = response["Item"]

        assert item["connectionId"] == "conn-abc-123"
        assert "connectedAt" in item
        assert int(item["connectedAt"]) > 0


def test_connect_stores_timestamp_as_milliseconds():
    """The connectedAt value should be a Unix timestamp in milliseconds."""
    with mock_aws():
        ddb = _create_connection_table()
        import ws_connect.handler as ws_mod

        importlib.reload(ws_mod)

        ws_mod.handler(_make_connect_event("conn-ts-check"), None)

        table = ddb.Table("ConnectionTable")
        item = table.get_item(Key={"connectionId": "conn-ts-check"})["Item"]

        # Millisecond timestamps are > 1_000_000_000_000 (Sep 2001+)
        assert item["connectedAt"] > 1_000_000_000_000


def test_connect_returns_200():
    """Connect handler should always return statusCode 200."""
    with mock_aws():
        _create_connection_table()
        import ws_connect.handler as ws_mod

        importlib.reload(ws_mod)

        result = ws_mod.handler(_make_connect_event("conn-200"), None)
        assert result["statusCode"] == 200
