"""Unit tests for the WebSocket $default Lambda handler.

Covers:
- Default handler returns statusCode 200
- No AWS resources are needed
"""

from ws_default.handler import handler


# ── Tests ────────────────────────────────────────────────────────────────────


def test_default_returns_200():
    """Default handler should return statusCode 200."""
    event = {"requestContext": {"connectionId": "conn-default"}}
    result = handler(event, None)
    assert result == {"statusCode": 200}


def test_default_returns_200_with_body():
    """Default handler should return 200 even when the event has a body."""
    event = {
        "requestContext": {"connectionId": "conn-default"},
        "body": '{"action": "ping"}',
    }
    result = handler(event, None)
    assert result == {"statusCode": 200}


def test_default_returns_200_with_empty_event():
    """Default handler should return 200 for a minimal event."""
    result = handler({}, None)
    assert result == {"statusCode": 200}
