"""Shared data models, validation, and utility functions for the IoT Home Backend.

This module defines device type constants, telemetry/command message schemas,
MQTT topic construction, serialization helpers, and IoT policy generation.
"""

import json
from collections import defaultdict

# ── Device type constants ────────────────────────────────────────────────────

DEVICE_TYPES = [
    "light",
    "ac",
    "tv",
    "speaker",
    "lock",
    "plug",
    "fan",
    "camera",
    "door",
]

# Mapping of each device type to its type-specific state properties.
# Every device type implicitly supports the "on" property (power state),
# except lock and door which use "locked" and "open" respectively.
DEVICE_TYPE_PROPERTIES = {
    "light": ["brightness", "color"],
    "ac": ["temp"],
    "tv": [],
    "speaker": [],
    "lock": ["locked"],
    "plug": [],
    "fan": ["speed"],
    "camera": [],
    "door": ["open"],
}

# Required top-level fields in every telemetry message
_TELEMETRY_REQUIRED_FIELDS = {"deviceId", "roomId", "type", "timestamp", "state"}


# ── Validation ───────────────────────────────────────────────────────────────


def validate_telemetry(payload):
    """Validate that a telemetry payload contains all required fields.

    Args:
        payload: A dict representing the telemetry message.

    Returns:
        True if the payload is valid, False otherwise.
    """
    if not isinstance(payload, dict):
        return False

    for field in _TELEMETRY_REQUIRED_FIELDS:
        if field not in payload:
            return False

    if not isinstance(payload["state"], dict):
        return False

    if payload["type"] not in DEVICE_TYPES:
        return False

    return True


# ── MQTT topic construction ──────────────────────────────────────────────────


def build_telemetry_topic(device_id):
    """Build the MQTT telemetry topic for a device.

    Args:
        device_id: The unique device identifier string.

    Returns:
        The telemetry topic string: ``home/devices/{device_id}/telemetry``
    """
    return f"home/devices/{device_id}/telemetry"


def build_command_topic(device_id):
    """Build the MQTT command topic for a device.

    Args:
        device_id: The unique device identifier string.

    Returns:
        The command topic string: ``home/devices/{device_id}/command``
    """
    return f"home/devices/{device_id}/command"


# ── Serialization / deserialization ──────────────────────────────────────────


def serialize_telemetry(device_state):
    """Serialize a device state dict into a telemetry JSON string.

    The *device_state* dict is expected to contain at least ``deviceId``,
    ``roomId``, ``type``, ``timestamp``, and ``state``.

    Args:
        device_state: A dict representing the full telemetry message.

    Returns:
        A JSON string representation of the device state.
    """
    return json.dumps(device_state)


def deserialize_telemetry(json_str):
    """Deserialize a telemetry JSON string back into a dict.

    Args:
        json_str: A JSON string produced by :func:`serialize_telemetry`.

    Returns:
        A dict representing the telemetry message.
    """
    return json.loads(json_str)


# ── Command application ─────────────────────────────────────────────────────


def apply_command(device_state, command_params):
    """Apply command parameters to a device state, returning a new state.

    Only the properties present in *command_params* are changed; all other
    properties in the original *device_state* are preserved.

    Args:
        device_state: The current device state dict.
        command_params: A dict of property names → new values to apply.

    Returns:
        A **new** dict representing the updated device state.
    """
    new_state = dict(device_state)
    new_state.update(command_params)
    return new_state


# ── Device grouping ──────────────────────────────────────────────────────────


def group_devices_by_room(device_records):
    """Group a list of device records by their ``roomId``.

    Args:
        device_records: An iterable of dicts, each containing at least a
            ``roomId`` key.

    Returns:
        A dict mapping each ``roomId`` to a list of device records belonging
        to that room.
    """
    groups = defaultdict(list)
    for record in device_records:
        groups[record["roomId"]].append(record)
    return dict(groups)


# ── IoT policy generation ───────────────────────────────────────────────────


def build_iot_policy(device_id):
    """Generate an AWS IoT policy document for a specific device.

    The policy restricts the device to:
    - **Publish** only to ``home/devices/{device_id}/telemetry``
    - **Subscribe** only to ``home/devices/{device_id}/command``
    - **Connect** with its own client ID

    Args:
        device_id: The unique device identifier string.

    Returns:
        A dict representing the IoT policy document.
    """
    telemetry_topic = build_telemetry_topic(device_id)
    command_topic = build_command_topic(device_id)

    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": "iot:Connect",
                "Resource": f"arn:aws:iot:*:*:client/{device_id}",
            },
            {
                "Effect": "Allow",
                "Action": "iot:Publish",
                "Resource": f"arn:aws:iot:*:*:topic/{telemetry_topic}",
            },
            {
                "Effect": "Allow",
                "Action": "iot:Subscribe",
                "Resource": f"arn:aws:iot:*:*:topicfilter/{command_topic}",
            },
            {
                "Effect": "Allow",
                "Action": "iot:Receive",
                "Resource": f"arn:aws:iot:*:*:topic/{command_topic}",
            },
        ],
    }
