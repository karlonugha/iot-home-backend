"""Unit tests for the WebSocket $disconnect Lambda handler.

Covers:
- Disconnect handler removes connectionId from Connection_Table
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


def _make_disconnect_event(connection_id):
    """Build a minimal WebSocket $disconnect event."""
    return {"requestContext": {"connectionId": connection_id}}


# ── Tests ────────────────────────────────────────────────────────────────────


def test_disconnect_removes_connection_id():
    """Disconnect handler should delete the connectionId from Connection_Table."""
    with mock_aws():
        ddb = _create_connection_table()
        table = ddb.Table("ConnectionTable")

        # Pre-populate a connection
        table.put_item(
            Item={"connectionId": "conn-to-remove", "connectedAt": 1700000000000}
        )

        import ws_disconnect.handler as ws_mod

        importlib.reload(ws_mod)

        result = ws_mod.handler(_make_disconnect_event("conn-to-remove"), None)

        assert result == {"statusCode": 200}

        # Verify the connection was removed
        response = table.get_item(Key={"connectionId": "conn-to-remove"})
        assert "Item" not in response


def test_disconnect_only_removes_target_connection():
    """Disconnect should only remove the specified connection, leaving others intact."""
    with mock_aws():
        ddb = _create_connection_table()
        table = ddb.Table("ConnectionTable")

        table.put_item(
            Item={"connectionId": "conn-keep", "connectedAt": 1700000000000}
        )
        table.put_item(
            Item={"connectionId": "conn-remove", "connectedAt": 1700000000001}
        )

        import ws_disconnect.handler as ws_mod

        importlib.reload(ws_mod)

        ws_mod.handler(_make_disconnect_event("conn-remove"), None)

        # conn-keep should still exist
        response = table.get_item(Key={"connectionId": "conn-keep"})
        assert "Item" in response

        # conn-remove should be gone
        response = table.get_item(Key={"connectionId": "conn-remove"})
        assert "Item" not in response


def test_disconnect_returns_200():
    """Disconnect handler should always return statusCode 200."""
    with mock_aws():
        _create_connection_table()
        import ws_disconnect.handler as ws_mod

        importlib.reload(ws_mod)

        result = ws_mod.handler(_make_disconnect_event("conn-200"), None)
        assert result["statusCode"] == 200
