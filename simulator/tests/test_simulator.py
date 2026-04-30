"""Unit tests for the IoT Home Simulator.

Tests device definitions, command handling, temperature drift clamping,
and motion event probability for cameras.
"""

import copy
import random
from unittest.mock import patch

from simulator.devices import DEVICES, DEVICE_BY_ID, ROOM_IDS
from simulator.device_behavior import (
    apply_command_to_device,
    apply_drift,
    AC_TEMP_MIN,
    AC_TEMP_MAX,
    CAMERA_MOTION_PROBABILITY,
)


# ── Device definitions ───────────────────────────────────────────────────────


class TestDeviceDefinitions:
    """Test that device definitions match the frontend's 16 devices."""

    def test_total_device_count(self):
        # Frontend initialRooms: 5 living + 4 bedroom + 3 kitchen + 3 garage
        assert len(DEVICES) == 15

    def test_four_rooms(self):
        assert set(ROOM_IDS) == {"living", "bedroom", "kitchen", "garage"}

    def test_living_room_devices(self):
        living = [d for d in DEVICES if d["roomId"] == "living"]
        assert len(living) == 5
        ids = {d["deviceId"] for d in living}
        assert ids == {"l1", "l2", "l3", "l4", "l5"}

    def test_bedroom_devices(self):
        bedroom = [d for d in DEVICES if d["roomId"] == "bedroom"]
        assert len(bedroom) == 4
        ids = {d["deviceId"] for d in bedroom}
        assert ids == {"b1", "b2", "b3", "b4"}

    def test_kitchen_devices(self):
        kitchen = [d for d in DEVICES if d["roomId"] == "kitchen"]
        assert len(kitchen) == 3
        ids = {d["deviceId"] for d in kitchen}
        assert ids == {"k1", "k2", "k3"}

    def test_garage_devices(self):
        garage = [d for d in DEVICES if d["roomId"] == "garage"]
        assert len(garage) == 3
        ids = {d["deviceId"] for d in garage}
        assert ids == {"g1", "g2", "g3"}

    def test_device_types(self):
        expected = {
            "l1": "light", "l2": "light", "l3": "tv", "l4": "ac", "l5": "speaker",
            "b1": "light", "b2": "light", "b3": "ac", "b4": "lock",
            "k1": "light", "k2": "plug", "k3": "fan",
            "g1": "light", "g2": "door", "g3": "camera",
        }
        for device_id, expected_type in expected.items():
            assert DEVICE_BY_ID[device_id]["type"] == expected_type

    def test_device_names(self):
        expected = {
            "l1": "Main Light", "l2": "Floor Lamp", "l3": "Smart TV",
            "l4": "AC Unit", "l5": "Smart Speaker",
            "b1": "Ceiling Light", "b2": "Bedside Lamp",
            "b3": "AC Unit", "b4": "Smart Lock",
            "k1": "Ceiling Light", "k2": "Smart Plug", "k3": "Exhaust Fan",
            "g1": "Garage Light", "g2": "Garage Door", "g3": "Security Cam",
        }
        for device_id, expected_name in expected.items():
            assert DEVICE_BY_ID[device_id]["name"] == expected_name

    def test_each_device_has_required_keys(self):
        for device in DEVICES:
            assert "deviceId" in device
            assert "roomId" in device
            assert "name" in device
            assert "type" in device
            assert "state" in device

    def test_light_initial_states(self):
        l1 = DEVICE_BY_ID["l1"]
        assert l1["state"] == {"on": True, "brightness": 80, "color": "#ffd700"}
        l2 = DEVICE_BY_ID["l2"]
        assert l2["state"] == {"on": False, "brightness": 60, "color": "#ffffff"}

    def test_ac_initial_states(self):
        l4 = DEVICE_BY_ID["l4"]
        assert l4["state"] == {"on": True, "temp": 22}
        b3 = DEVICE_BY_ID["b3"]
        assert b3["state"] == {"on": False, "temp": 20}

    def test_lock_initial_state(self):
        b4 = DEVICE_BY_ID["b4"]
        assert b4["state"] == {"locked": True}

    def test_fan_initial_state(self):
        k3 = DEVICE_BY_ID["k3"]
        assert k3["state"] == {"on": False, "speed": 2}

    def test_door_initial_state(self):
        g2 = DEVICE_BY_ID["g2"]
        assert g2["state"] == {"open": False}


# ── Command handling ─────────────────────────────────────────────────────────


class TestCommandHandling:
    """Test command application for each device type."""

    def test_light_toggle(self):
        device = copy.deepcopy(DEVICE_BY_ID["l1"])
        apply_command_to_device(device, {"on": False})
        assert device["state"]["on"] is False
        assert device["state"]["brightness"] == 80  # unchanged

    def test_light_brightness(self):
        device = copy.deepcopy(DEVICE_BY_ID["l1"])
        apply_command_to_device(device, {"brightness": 50})
        assert device["state"]["brightness"] == 50
        assert device["state"]["on"] is True  # unchanged

    def test_light_color(self):
        device = copy.deepcopy(DEVICE_BY_ID["l1"])
        apply_command_to_device(device, {"color": "#ff0000"})
        assert device["state"]["color"] == "#ff0000"

    def test_ac_temp(self):
        device = copy.deepcopy(DEVICE_BY_ID["l4"])
        apply_command_to_device(device, {"temp": 25})
        assert device["state"]["temp"] == 25
        assert device["state"]["on"] is True

    def test_lock_toggle(self):
        device = copy.deepcopy(DEVICE_BY_ID["b4"])
        apply_command_to_device(device, {"locked": False})
        assert device["state"]["locked"] is False

    def test_fan_speed(self):
        device = copy.deepcopy(DEVICE_BY_ID["k3"])
        apply_command_to_device(device, {"speed": 3, "on": True})
        assert device["state"]["speed"] == 3
        assert device["state"]["on"] is True

    def test_door_open(self):
        device = copy.deepcopy(DEVICE_BY_ID["g2"])
        apply_command_to_device(device, {"open": True})
        assert device["state"]["open"] is True

    def test_tv_toggle(self):
        device = copy.deepcopy(DEVICE_BY_ID["l3"])
        apply_command_to_device(device, {"on": False})
        assert device["state"]["on"] is False

    def test_speaker_toggle(self):
        device = copy.deepcopy(DEVICE_BY_ID["l5"])
        apply_command_to_device(device, {"on": False})
        assert device["state"]["on"] is False

    def test_plug_toggle(self):
        device = copy.deepcopy(DEVICE_BY_ID["k2"])
        apply_command_to_device(device, {"on": False})
        assert device["state"]["on"] is False

    def test_camera_toggle(self):
        device = copy.deepcopy(DEVICE_BY_ID["g3"])
        apply_command_to_device(device, {"on": False})
        assert device["state"]["on"] is False


# ── Temperature drift clamping ───────────────────────────────────────────────


class TestTemperatureDrift:
    """Test AC temperature drift stays clamped to [16, 30]."""

    def test_drift_at_lower_bound(self):
        device = {
            "deviceId": "test", "roomId": "r", "name": "AC",
            "type": "ac", "state": {"on": True, "temp": AC_TEMP_MIN},
        }
        # Run many cycles — temp should never go below AC_TEMP_MIN
        for _ in range(500):
            apply_drift(device)
            assert device["state"]["temp"] >= AC_TEMP_MIN

    def test_drift_at_upper_bound(self):
        device = {
            "deviceId": "test", "roomId": "r", "name": "AC",
            "type": "ac", "state": {"on": True, "temp": AC_TEMP_MAX},
        }
        for _ in range(500):
            apply_drift(device)
            assert device["state"]["temp"] <= AC_TEMP_MAX

    def test_drift_mid_range(self):
        device = {
            "deviceId": "test", "roomId": "r", "name": "AC",
            "type": "ac", "state": {"on": True, "temp": 23.0},
        }
        for _ in range(100):
            apply_drift(device)
            assert AC_TEMP_MIN <= device["state"]["temp"] <= AC_TEMP_MAX


# ── Camera motion events ────────────────────────────────────────────────────


class TestCameraMotion:
    """Test camera motion event probability."""

    def test_motion_events_occur(self):
        """Over many cycles, at least some motion events should occur."""
        device = {
            "deviceId": "test", "roomId": "r", "name": "Cam",
            "type": "camera", "state": {"on": True},
        }
        motion_count = 0
        n_cycles = 1000
        random.seed(42)
        for _ in range(n_cycles):
            apply_drift(device)
            if device["state"].get("motion"):
                motion_count += 1
        # With 5% probability over 1000 cycles, we expect ~50 events.
        # Allow a wide range to avoid flakiness.
        assert motion_count > 0, "Expected at least some motion events"
        assert motion_count < n_cycles, "Not every cycle should have motion"

    def test_motion_is_boolean(self):
        device = {
            "deviceId": "test", "roomId": "r", "name": "Cam",
            "type": "camera", "state": {"on": True},
        }
        apply_drift(device)
        assert isinstance(device["state"]["motion"], bool)


# ── No-drift device types ───────────────────────────────────────────────────


class TestNoDrift:
    """Verify that device types without drift are unaffected."""

    def test_light_no_drift(self):
        device = copy.deepcopy(DEVICE_BY_ID["l1"])
        original = copy.deepcopy(device["state"])
        apply_drift(device)
        assert device["state"] == original

    def test_fan_no_drift(self):
        device = copy.deepcopy(DEVICE_BY_ID["k3"])
        original = copy.deepcopy(device["state"])
        apply_drift(device)
        assert device["state"] == original

    def test_tv_no_drift(self):
        device = copy.deepcopy(DEVICE_BY_ID["l3"])
        original = copy.deepcopy(device["state"])
        apply_drift(device)
        assert device["state"] == original

    def test_lock_no_drift(self):
        device = copy.deepcopy(DEVICE_BY_ID["b4"])
        original = copy.deepcopy(device["state"])
        apply_drift(device)
        assert device["state"] == original

    def test_door_no_drift(self):
        device = copy.deepcopy(DEVICE_BY_ID["g2"])
        original = copy.deepcopy(device["state"])
        apply_drift(device)
        assert device["state"] == original
