"""Command Lambda – handles REST API requests for device queries and commands.

Responsibilities:
1. GET /devices – return all device states grouped by room.
2. GET /devices/{deviceId} – return a single device state.
3. POST /devices/{deviceId}/command – publish a command to a device via MQTT.
"""

import json
import logging
import os
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

from shared.models import build_command_topic, group_devices_by_room

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ── AWS resource initialisation ──────────────────────────────────────────────

dynamodb = boto3.resource("dynamodb")
device_table = dynamodb.Table(os.environ["DEVICE_TABLE_NAME"])
iot_client = boto3.client("iot-data", endpoint_url=os.environ.get("IOT_ENDPOINT"))

# Human-readable room names
ROOM_NAMES = {
    "living": "Living Room",
    "bedroom": "Bedroom",
    "kitchen": "Kitchen",
    "garage": "Garage",
}

# ── CORS headers applied to every response ───────────────────────────────────

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
}


# ── Helpers ──────────────────────────────────────────────────────────────────


class _DecimalEncoder(json.JSONEncoder):
    """Encode :class:`~decimal.Decimal` values returned by DynamoDB."""

    def default(self, o):
        if isinstance(o, Decimal):
            # Return int when there is no fractional part, float otherwise
            if o % 1 == 0:
                return int(o)
            return float(o)
        return super().default(o)


def _response(status_code, body):
    """Build an API Gateway proxy response with CORS headers."""
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, cls=_DecimalEncoder),
    }


# ── Route handlers ───────────────────────────────────────────────────────────


def _get_all_devices():
    """GET /devices – scan table, group by room, return with room names."""
    try:
        items = device_table.scan().get("Items", [])
    except ClientError as exc:
        logger.error("DynamoDB scan failed: %s", exc)
        return _response(500, {"error": "Internal server error"})

    grouped = group_devices_by_room(items)

    rooms = []
    for room_id, devices in grouped.items():
        rooms.append(
            {
                "roomId": room_id,
                "name": ROOM_NAMES.get(room_id, room_id),
                "devices": devices,
            }
        )

    return _response(200, {"rooms": rooms})


def _get_device(device_id):
    """GET /devices/{deviceId} – return a single device or 404."""
    try:
        response = device_table.get_item(Key={"deviceId": device_id})
    except ClientError as exc:
        logger.error("DynamoDB get_item failed: %s", exc)
        return _response(500, {"error": "Internal server error"})

    item = response.get("Item")
    if item is None:
        return _response(404, {"error": "Device not found", "deviceId": device_id})

    return _response(200, item)


def _post_command(device_id, body_str):
    """POST /devices/{deviceId}/command – validate and publish MQTT command."""
    # Parse and validate body
    try:
        body = json.loads(body_str) if isinstance(body_str, str) else body_str
    except (json.JSONDecodeError, TypeError):
        return _response(
            400,
            {"error": "Invalid request", "details": "command and params are required"},
        )

    if not isinstance(body, dict) or "command" not in body or "params" not in body:
        return _response(
            400,
            {"error": "Invalid request", "details": "command and params are required"},
        )

    topic = build_command_topic(device_id)
    payload = json.dumps(
        {"command": body["command"], "params": body["params"]}
    )

    try:
        iot_client.publish(topic=topic, qos=1, payload=payload)
    except ClientError as exc:
        logger.error("IoT publish failed for %s: %s", device_id, exc)
        return _response(
            502,
            {
                "error": "Failed to publish command",
                "details": str(exc),
            },
        )

    return _response(200, {"message": "Command sent", "deviceId": device_id})


# ── Lambda entry point ───────────────────────────────────────────────────────


def handler(event, context):
    """Route REST API requests for device queries and commands."""
    http_method = event.get("httpMethod", "")
    path = event.get("path", "")
    path_params = event.get("pathParameters") or {}

    # GET /devices
    if http_method == "GET" and path == "/devices":
        return _get_all_devices()

    # GET /devices/{deviceId}
    if http_method == "GET" and path_params.get("deviceId"):
        return _get_device(path_params["deviceId"])

    # POST /devices/{deviceId}/command
    if http_method == "POST" and path_params.get("deviceId"):
        return _post_command(path_params["deviceId"], event.get("body"))

    return _response(400, {"error": "Unsupported route"})
