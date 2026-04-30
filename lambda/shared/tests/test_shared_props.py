"""Property-based tests for shared data models using Hypothesis.

Each test maps to a Correctness Property from the design document and runs
a minimum of 100 iterations with randomly generated inputs (configured via
conftest.py Hypothesis profile).
"""

import json

from hypothesis import given
from hypothesis import strategies as st
from hypothesis.strategies import composite

from shared.models import (
    DEVICE_TYPE_PROPERTIES,
    DEVICE_TYPES,
    build_command_topic,
    build_iot_policy,
    build_telemetry_topic,
    deserialize_telemetry,
    group_devices_by_room,
    serialize_telemetry,
)


# ── Shared strategies ────────────────────────────────────────────────────────

# Strategy for generating arbitrary device ID strings (non-empty, printable)
device_id_st = st.text(min_size=1, max_size=50)


# ── Property 2: MQTT topic construction ──────────────────────────────────────
# **Validates: Requirements 2.2, 3.2**


class TestMqttTopicConstruction:
    """Property 2: MQTT topic construction.

    For any valid deviceId string, the telemetry topic SHALL equal
    `home/devices/{deviceId}/telemetry` and the command topic SHALL equal
    `home/devices/{deviceId}/command`, where `{deviceId}` is the exact
    deviceId value with no transformation.
    """

    @given(device_id=device_id_st)
    def test_telemetry_topic_format(self, device_id):
        """**Validates: Requirements 2.2, 3.2**

        The telemetry topic must follow the pattern
        home/devices/{deviceId}/telemetry with the exact deviceId embedded.
        """
        topic = build_telemetry_topic(device_id)
        assert topic == f"home/devices/{device_id}/telemetry"

    @given(device_id=device_id_st)
    def test_command_topic_format(self, device_id):
        """**Validates: Requirements 2.2, 3.2**

        The command topic must follow the pattern
        home/devices/{deviceId}/command with the exact deviceId embedded.
        """
        topic = build_command_topic(device_id)
        assert topic == f"home/devices/{device_id}/command"

    @given(device_id=device_id_st)
    def test_telemetry_topic_contains_device_id(self, device_id):
        """**Validates: Requirements 2.2, 3.2**

        The telemetry topic must contain the exact deviceId with no
        transformation applied.
        """
        topic = build_telemetry_topic(device_id)
        assert device_id in topic
        # Verify prefix and suffix
        assert topic.startswith("home/devices/")
        assert topic.endswith("/telemetry")

    @given(device_id=device_id_st)
    def test_command_topic_contains_device_id(self, device_id):
        """**Validates: Requirements 2.2, 3.2**

        The command topic must contain the exact deviceId with no
        transformation applied.
        """
        topic = build_command_topic(device_id)
        assert device_id in topic
        assert topic.startswith("home/devices/")
        assert topic.endswith("/command")


# ── Property 3: Telemetry message serialization round-trip ───────────────────
# **Validates: Requirements 2.3**


@composite
def device_state_st(draw):
    """Generate a random valid device state for any device type.

    Produces a telemetry message dict with all required fields (deviceId,
    roomId, type, timestamp) and type-specific state properties.
    """
    device_type = draw(st.sampled_from(DEVICE_TYPES))
    device_id = draw(st.text(min_size=1, max_size=20))
    room_id = draw(st.text(min_size=1, max_size=20))
    timestamp = draw(st.integers(min_value=0, max_value=2**53))

    # Build state dict with type-specific properties
    state = {}

    # Most device types have an "on" property, except lock and door
    if device_type not in ("lock", "door"):
        state["on"] = draw(st.booleans())

    type_props = DEVICE_TYPE_PROPERTIES[device_type]
    for prop in type_props:
        if prop == "brightness":
            state["brightness"] = draw(st.integers(min_value=10, max_value=100))
        elif prop == "color":
            # Generate hex color strings
            r = draw(st.integers(min_value=0, max_value=255))
            g = draw(st.integers(min_value=0, max_value=255))
            b = draw(st.integers(min_value=0, max_value=255))
            state["color"] = f"#{r:02x}{g:02x}{b:02x}"
        elif prop == "temp":
            state["temp"] = draw(st.integers(min_value=16, max_value=30))
        elif prop == "locked":
            state["locked"] = draw(st.booleans())
        elif prop == "open":
            state["open"] = draw(st.booleans())
        elif prop == "speed":
            state["speed"] = draw(st.integers(min_value=1, max_value=3))

    return {
        "deviceId": device_id,
        "roomId": room_id,
        "type": device_type,
        "timestamp": timestamp,
        "state": state,
    }


class TestTelemetrySerializationRoundTrip:
    """Property 3: Telemetry message serialization round-trip.

    For any valid device state, serializing to JSON and deserializing back
    SHALL produce an object equivalent to the original state.
    """

    @given(state=device_state_st())
    def test_round_trip_equivalence(self, state):
        """**Validates: Requirements 2.3**

        Serialize then deserialize must produce an equivalent object.
        """
        json_str = serialize_telemetry(state)
        restored = deserialize_telemetry(json_str)
        assert restored == state

    @given(state=device_state_st())
    def test_serialized_is_valid_json(self, state):
        """**Validates: Requirements 2.3**

        The serialized output must be valid JSON.
        """
        json_str = serialize_telemetry(state)
        parsed = json.loads(json_str)
        assert isinstance(parsed, dict)

    @given(state=device_state_st())
    def test_required_fields_preserved(self, state):
        """**Validates: Requirements 2.3**

        All required fields (deviceId, roomId, type, timestamp) must be
        present after round-trip and type-specific properties preserved.
        """
        restored = deserialize_telemetry(serialize_telemetry(state))
        assert restored["deviceId"] == state["deviceId"]
        assert restored["roomId"] == state["roomId"]
        assert restored["type"] == state["type"]
        assert restored["timestamp"] == state["timestamp"]
        assert restored["state"] == state["state"]


# ── Property 9: Device grouping by room ──────────────────────────────────────
# **Validates: Requirements 8.1, 8.3**


@composite
def device_records_st(draw):
    """Generate a random list of device records with various roomIds."""
    room_ids = draw(
        st.lists(st.text(min_size=1, max_size=10), min_size=1, max_size=5)
    )
    records = draw(
        st.lists(
            st.builds(
                lambda did, rid: {"deviceId": did, "roomId": rid, "type": "light"},
                did=st.text(min_size=1, max_size=20),
                rid=st.sampled_from(room_ids),
            ),
            min_size=0,
            max_size=30,
        )
    )
    return records


class TestDeviceGroupingByRoom:
    """Property 9: Device grouping by room.

    For any set of device records, grouping by room SHALL produce a result
    where every device appears in exactly one group, no devices are lost or
    duplicated, and the total count matches the input.
    """

    @given(records=device_records_st())
    def test_total_count_matches_input(self, records):
        """**Validates: Requirements 8.1, 8.3**

        The total number of devices across all groups must equal the input count.
        """
        groups = group_devices_by_room(records)
        total = sum(len(devs) for devs in groups.values())
        assert total == len(records)

    @given(records=device_records_st())
    def test_every_device_in_correct_group(self, records):
        """**Validates: Requirements 8.1, 8.3**

        Every device must appear in the group matching its roomId.
        """
        groups = group_devices_by_room(records)
        for room_id, devices in groups.items():
            for device in devices:
                assert device["roomId"] == room_id

    @given(records=device_records_st())
    def test_no_devices_lost(self, records):
        """**Validates: Requirements 8.1, 8.3**

        Every input device must appear in exactly one group (no loss).
        """
        groups = group_devices_by_room(records)
        all_grouped = []
        for devices in groups.values():
            all_grouped.extend(devices)

        # Each record object should appear in the grouped output
        # Use identity checks (is) to verify no duplication or loss
        assert len(all_grouped) == len(records)
        for record in records:
            assert record in all_grouped

    @given(records=device_records_st())
    def test_no_devices_duplicated(self, records):
        """**Validates: Requirements 8.1, 8.3**

        No device should appear in more than one room group.
        """
        groups = group_devices_by_room(records)
        seen_ids = []
        for devices in groups.values():
            for device in devices:
                seen_ids.append(id(device))

        # All object ids should be unique (no object appears twice)
        assert len(seen_ids) == len(set(seen_ids))


# ── Property 10: IoT policy restricts device to own topics ───────────────────
# **Validates: Requirements 9.2**


class TestIotPolicyRestriction:
    """Property 10: IoT policy restricts device to own topics.

    For any deviceId, the generated IoT policy SHALL allow publish only to
    own telemetry topic and subscribe only to own command topic.
    """

    @given(device_id=device_id_st)
    def test_publish_only_to_own_telemetry(self, device_id):
        """**Validates: Requirements 9.2**

        The policy must allow publish only to the device's own telemetry topic.
        """
        policy = build_iot_policy(device_id)
        publish_stmts = [
            s for s in policy["Statement"] if s["Action"] == "iot:Publish"
        ]
        assert len(publish_stmts) == 1
        expected_topic = f"home/devices/{device_id}/telemetry"
        assert expected_topic in publish_stmts[0]["Resource"]

    @given(device_id=device_id_st)
    def test_subscribe_only_to_own_command(self, device_id):
        """**Validates: Requirements 9.2**

        The policy must allow subscribe only to the device's own command topic.
        """
        policy = build_iot_policy(device_id)
        sub_stmts = [
            s for s in policy["Statement"] if s["Action"] == "iot:Subscribe"
        ]
        assert len(sub_stmts) == 1
        expected_topic = f"home/devices/{device_id}/command"
        assert expected_topic in sub_stmts[0]["Resource"]

    @given(
        device_id=st.text(
            alphabet=st.characters(blacklist_characters="#+"),
            min_size=1,
            max_size=50,
        )
    )
    def test_no_wildcard_in_policy(self, device_id):
        """**Validates: Requirements 9.2**

        For device IDs that don't themselves contain MQTT wildcard characters,
        the policy must not introduce MQTT wildcards (+ or #) in any resource.
        """
        policy = build_iot_policy(device_id)
        for stmt in policy["Statement"]:
            if stmt["Action"] in ("iot:Publish", "iot:Subscribe", "iot:Receive"):
                assert "+" not in stmt["Resource"]
                assert "#" not in stmt["Resource"]

    @given(device_id=device_id_st)
    def test_policy_does_not_allow_other_device_topics(self, device_id):
        """**Validates: Requirements 9.2**

        The policy resources must reference only the given deviceId, not
        any other device's topics.
        """
        policy = build_iot_policy(device_id)
        for stmt in policy["Statement"]:
            resource = stmt["Resource"]
            # Every topic/topicfilter resource must contain the exact device_id
            if "topic/" in resource or "topicfilter/" in resource:
                assert f"/{device_id}/" in resource
