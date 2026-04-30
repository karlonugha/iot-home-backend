"""Device behavior logic for the IoT Home Simulator.

Provides per-type behavior functions for realistic state simulation
(temperature drift, random motion events) and command application.
"""

import random

# ── Constants ────────────────────────────────────────────────────────────────

AC_TEMP_MIN = 16
AC_TEMP_MAX = 30
AC_DRIFT_AMOUNT = 0.5

FAN_SPEED_MIN = 1
FAN_SPEED_MAX = 3

CAMERA_MOTION_PROBABILITY = 0.05  # ~5% chance per cycle


# ── Command application ─────────────────────────────────────────────────────


def apply_command_to_device(device, command_params):
    """Update a device's internal state based on received command parameters.

    Only the properties present in *command_params* are changed; all other
    properties in the device's state remain unchanged. The device dict is
    mutated in place and also returned for convenience.

    Args:
        device: A device definition dict with a ``state`` sub-dict.
        command_params: A dict of property names to new values.

    Returns:
        The same *device* dict with its ``state`` updated.
    """
    device["state"].update(command_params)
    return device


# ── Drift functions ──────────────────────────────────────────────────────────


def _drift_ac(state):
    """Apply ±0.5°C temperature drift, clamped to [16, 30]."""
    if "temp" not in state:
        return
    drift = random.uniform(-AC_DRIFT_AMOUNT, AC_DRIFT_AMOUNT)
    new_temp = state["temp"] + drift
    state["temp"] = max(AC_TEMP_MIN, min(AC_TEMP_MAX, round(new_temp, 2)))


def _drift_camera(state):
    """Randomly generate a motion event with ~5% probability."""
    state["motion"] = random.random() < CAMERA_MOTION_PROBABILITY


# Drift dispatch table — device types not listed here have no drift.
_DRIFT_HANDLERS = {
    "ac": _drift_ac,
    "camera": _drift_camera,
}


def apply_drift(device):
    """Apply realistic state variations based on device type.

    - **AC**: ±0.5°C temperature drift per cycle, clamped to [16, 30].
    - **Camera**: random motion events (~5% chance per cycle).
    - **Light, Fan, TV, Speaker, Lock, Plug, Door**: no drift.

    The device dict is mutated in place and also returned for convenience.

    Args:
        device: A device definition dict with ``type`` and ``state`` keys.

    Returns:
        The same *device* dict, possibly with its ``state`` modified.
    """
    handler = _DRIFT_HANDLERS.get(device["type"])
    if handler is not None:
        handler(device["state"])
    return device
