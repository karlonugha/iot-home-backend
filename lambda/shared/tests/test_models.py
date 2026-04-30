"""Unit tests for shared data models and validation."""

import json

from shared.models import (
    DEVICE_TYPE_PROPERTIES,
    DEVICE_TYPES,
    apply_command,
    build_command_topic,
    build_iot_policy,
    build_telemetry_topic,
    deserialize_telemetry,
    group_devices_by_room,
    serialize_telemetry,
    validate_telemetry,
)


# ── Device type constants ────────────────────────────────────────────────────


class TestDeviceTypes:
    def test_nine_device_types(self):
        assert len(DEVICE_TYPES) == 9

    def test_all_types_present(self):
        expected = {"light", "ac", "tv", "speaker", "lock", "plug", "fan", "camera", "door"}
        assert set(DEVICE_TYPES) == expected

    def test_all_types_have_properties_mapping(self):
        for dtype in DEVICE_TYPES:
            assert dtype in DEVICE_TYPE_PROPERTIES

    def test_light_properties(self):
        assert set(DEVICE_TYPE_PROPERTIES["light"]) == {"brightness", "color"}

    def test_ac_properties(self):
        assert DEVICE_TYPE_PROPERTIES["ac"] == ["temp"]

    def test_lock_properties(self):
        assert DEVICE_TYPE_PROPERTIES["lock"] == ["locked"]

    def test_door_properties(self):
        assert DEVICE_TYPE_PROPERTIES["door"] == ["open"]

    def test_fan_properties(self):
        assert DEVICE_TYPE_PROPERTIES["fan"] == ["speed"]


# ── Telemetry validation ─────────────────────────────────────────────────────


class TestValidateTelemetry:
    def _valid_payload(self):
        return {
            "deviceId": "l1",
            "roomId": "living",
            "type": "light",
            "timestamp": 1700000000000,
            "state": {"on": True, "brightness": 80},
        }

    def test_valid_payload(self):
        assert validate_telemetry(self._valid_payload()) is True

    def test_missing_device_id(self):
        p = self._valid_payload()
        del p["deviceId"]
        assert validate_telemetry(p) is False

    def test_missing_room_id(self):
        p = self._valid_payload()
        del p["roomId"]
        assert validate_telemetry(p) is False

    def test_missing_type(self):
        p = self._valid_payload()
        del p["type"]
        assert validate_telemetry(p) is False

    def test_missing_timestamp(self):
        p = self._valid_payload()
        del p["timestamp"]
        assert validate_telemetry(p) is False

    def test_missing_state(self):
        p = self._valid_payload()
        del p["state"]
        assert validate_telemetry(p) is False

    def test_state_not_dict(self):
        p = self._valid_payload()
        p["state"] = "not a dict"
        assert validate_telemetry(p) is False

    def test_invalid_type(self):
        p = self._valid_payload()
        p["type"] = "toaster"
        assert validate_telemetry(p) is False

    def test_non_dict_payload(self):
        assert validate_telemetry("not a dict") is False
        assert validate_telemetry(None) is False
        assert validate_telemetry(42) is False


# ── MQTT topic construction ──────────────────────────────────────────────────


class TestTopicConstruction:
    def test_telemetry_topic(self):
        assert build_telemetry_topic("l1") == "home/devices/l1/telemetry"

    def test_command_topic(self):
        assert build_command_topic("l1") == "home/devices/l1/command"

    def test_telemetry_topic_preserves_id(self):
        assert build_telemetry_topic("my-device-123") == "home/devices/my-device-123/telemetry"

    def test_command_topic_preserves_id(self):
        assert build_command_topic("my-device-123") == "home/devices/my-device-123/command"


# ── Serialization round-trip ─────────────────────────────────────────────────


class TestSerialization:
    def test_round_trip(self):
        state = {
            "deviceId": "l1",
            "roomId": "living",
            "type": "light",
            "timestamp": 1700000000000,
            "state": {"on": True, "brightness": 80, "color": "#ffd700"},
        }
        result = deserialize_telemetry(serialize_telemetry(state))
        assert result == state

    def test_serialize_produces_valid_json(self):
        state = {"deviceId": "a1", "state": {"temp": 22}}
        json_str = serialize_telemetry(state)
        parsed = json.loads(json_str)
        assert parsed == state


# ── Command application ──────────────────────────────────────────────────────


class TestApplyCommand:
    def test_changes_commanded_property(self):
        state = {"on": True, "brightness": 50, "color": "#fff"}
        result = apply_command(state, {"brightness": 90})
        assert result["brightness"] == 90

    def test_preserves_other_properties(self):
        state = {"on": True, "brightness": 50, "color": "#fff"}
        result = apply_command(state, {"brightness": 90})
        assert result["on"] is True
        assert result["color"] == "#fff"

    def test_returns_new_dict(self):
        state = {"on": True, "brightness": 50}
        result = apply_command(state, {"on": False})
        assert result is not state
        assert state["on"] is True  # original unchanged

    def test_multiple_params(self):
        state = {"on": False, "brightness": 30, "color": "#000"}
        result = apply_command(state, {"on": True, "brightness": 100})
        assert result == {"on": True, "brightness": 100, "color": "#000"}


# ── Device grouping ──────────────────────────────────────────────────────────


class TestGroupDevicesByRoom:
    def test_groups_correctly(self):
        records = [
            {"deviceId": "l1", "roomId": "living"},
            {"deviceId": "l2", "roomId": "living"},
            {"deviceId": "b1", "roomId": "bedroom"},
        ]
        groups = group_devices_by_room(records)
        assert len(groups) == 2
        assert len(groups["living"]) == 2
        assert len(groups["bedroom"]) == 1

    def test_empty_list(self):
        assert group_devices_by_room([]) == {}

    def test_single_room(self):
        records = [
            {"deviceId": "k1", "roomId": "kitchen"},
            {"deviceId": "k2", "roomId": "kitchen"},
        ]
        groups = group_devices_by_room(records)
        assert len(groups) == 1
        assert len(groups["kitchen"]) == 2

    def test_preserves_all_devices(self):
        records = [
            {"deviceId": "a", "roomId": "r1"},
            {"deviceId": "b", "roomId": "r2"},
            {"deviceId": "c", "roomId": "r1"},
        ]
        groups = group_devices_by_room(records)
        total = sum(len(devs) for devs in groups.values())
        assert total == len(records)


# ── IoT policy generation ───────────────────────────────────────────────────


class TestBuildIotPolicy:
    def test_policy_structure(self):
        policy = build_iot_policy("l1")
        assert policy["Version"] == "2012-10-17"
        assert len(policy["Statement"]) == 4

    def test_publish_restricted_to_own_telemetry(self):
        policy = build_iot_policy("l1")
        publish_stmt = [s for s in policy["Statement"] if s["Action"] == "iot:Publish"]
        assert len(publish_stmt) == 1
        assert "home/devices/l1/telemetry" in publish_stmt[0]["Resource"]

    def test_subscribe_restricted_to_own_command(self):
        policy = build_iot_policy("l1")
        sub_stmt = [s for s in policy["Statement"] if s["Action"] == "iot:Subscribe"]
        assert len(sub_stmt) == 1
        assert "home/devices/l1/command" in sub_stmt[0]["Resource"]

    def test_connect_restricted_to_own_client_id(self):
        policy = build_iot_policy("dev42")
        connect_stmt = [s for s in policy["Statement"] if s["Action"] == "iot:Connect"]
        assert len(connect_stmt) == 1
        assert "client/dev42" in connect_stmt[0]["Resource"]

    def test_no_wildcard_topics(self):
        policy = build_iot_policy("l1")
        for stmt in policy["Statement"]:
            if stmt["Action"] in ("iot:Publish", "iot:Subscribe", "iot:Receive"):
                assert "+" not in stmt["Resource"]
                assert "#" not in stmt["Resource"]
