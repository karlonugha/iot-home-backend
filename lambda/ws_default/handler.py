"""WebSocket $default Lambda – no-op acknowledgment for unrouted messages."""


def handler(event, context):
    """Return a 200 acknowledgment for any unrouted WebSocket message."""
    return {"statusCode": 200}
