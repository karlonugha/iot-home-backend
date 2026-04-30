"""Event Processor Lambda – processes device telemetry from IoT Rules Engine.

Responsibilities:
1. Validate incoming telemetry payload.
2. Persist / update device state in DynamoDB Device_Table.
3. Broadcast the updated state to all active WebSocket connections.
"""

import json
import logging
import os
import time

import boto3
from botocore.exceptions import ClientError

from shared.models import validate_telemetry

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ── AWS resource initialisation ──────────────────────────────────────────────

dynamodb = boto3.resource("dynamodb")
device_table = dynamodb.Table(os.environ["DEVICE_TABLE_NAME"])
connection_table = dynamodb.Table(os.environ["CONNECTION_TABLE_NAME"])


def _build_device_item(event):
    """Build a flat DynamoDB item from a telemetry event.

    The item merges top-level fields (deviceId, roomId, name, type) with the
    nested ``state`` properties and adds a ``lastUpdated`` timestamp.
    """
    item = {
        "deviceId": event["deviceId"],
        "roomId": event["roomId"],
        "type": event["type"],
        "lastUpdated": int(time.time() * 1000),
    }

    # Optional top-level field
    if "name" in event:
        item["name"] = event["name"]

    # Flatten state properties into the top-level item
    state = event.get("state", {})
    for key, value in state.items():
        item[key] = value

    return item


def _broadcast(device_item):
    """Send *device_item* to every active WebSocket connection.

    Stale connections (``GoneException``) are automatically removed from the
    Connection_Table.  Other errors are logged but do not abort the broadcast.
    """
    endpoint_url = os.environ["WEBSOCKET_ENDPOINT"]
    apigw = boto3.client(
        "apigatewaymanagementapi", endpoint_url=endpoint_url
    )

    # Fetch all active connections
    connections = connection_table.scan().get("Items", [])

    payload = json.dumps(device_item).encode("utf-8")

    for conn in connections:
        connection_id = conn["connectionId"]
        try:
            apigw.post_to_connection(
                ConnectionId=connection_id, Data=payload
            )
        except apigw.exceptions.GoneException:
            logger.info("Removing stale connection %s", connection_id)
            connection_table.delete_item(Key={"connectionId": connection_id})
        except ClientError as exc:
            logger.error(
                "Failed to post to connection %s: %s", connection_id, exc
            )


# ── Lambda entry point ───────────────────────────────────────────────────────


def handler(event, context):
    """Process device telemetry, persist to DynamoDB, broadcast via WebSocket."""

    # 1. Validate
    if not validate_telemetry(event):
        logger.error("Invalid telemetry payload: %s", json.dumps(event))
        return {"statusCode": 400, "body": "Invalid telemetry payload"}

    # 2. Persist device state
    device_item = _build_device_item(event)
    device_table.put_item(Item=device_item)
    logger.info("Persisted device state for %s", device_item["deviceId"])

    # 3. Broadcast to WebSocket clients
    _broadcast(device_item)

    return {"statusCode": 200, "body": "OK"}
