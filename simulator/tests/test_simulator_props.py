"""Property-based tests for the IoT Home Simulator.

Uses Hypothesis to verify correctness properties for command state
transformation and simulator drift bounds.
"""

import copy

from hypothesis import given, settings, assume
import hypothesis.strategies as st

from simulator.device_behavior import (
    apply_command_to_device,
    apply_drift,
    AC_TEMP_MIN,
    AC_TEMP_MAX,
    FAN_SPEED_MIN,
    FAN_SPEED_MAX,
)


# ── Strategies ───────────────────────────────────────────────────────────────

# Strategy for generating a valid device type and its matching state
_DEVICE_TYPE_STATE_STRATEGIES = {
    "light": st.fixed_dictionaries(
        {
            "on": st.booleans(),
            "brightness": st.integers(min_value=10, max_value=100),
            "color": st.from_regex(r"#[0-9a-f]{6}", fullmatch=True),
        }
    ),
    "ac": st.fixed_dictionaries(
        {
            "on": st.booleans(),
            "temp": st.floats(
                min_value=AC_TEMP_MIN, max_value=AC_TEMP_MAX,
                allow_nan=False, allow_infinity=False,
            ),
        }
    ),
    "tv": st.fixed_dictionaries({"on": st.booleans()}),
    "speaker": st.fixed_dictionaries({"on": st.booleans()}),
    "lock": st.fixed_dictionaries({"locked": st.booleans()}),
    "plug": st.fixed_dictionaries({"on": st.booleans()}),
    "fan": st.fixed_dictionaries(
        {
            "on": st.booleans(),
            "speed": st.integers(min_value=FAN_SPEED_MIN, max_value=FAN_SPEED_MAX),
        }
    ),
    "camera": st.fixed_dictionaries({"on": st.booleans()}),
    "door": st.fixed_dictionaries({"open": st.booleans()}),
}


@st.composite
def device_with_state(draw):
    """Generate a random device with a type-appropriate state."""
    device_type = draw(st.sampled_from(list(_DEVICE_TYPE_STATE_STRATEGIES.keys())))
    state = draw(_DEVICE_TYPE_STATE_STRATEGIES[device_type])
    device_id = draw(st.from_regex(r"[a-z][0-9]", fullmatch=True))
    room_id = draw(st.sampled_from(["living", "bedroom", "kitchen", "garage"]))
    return {
        "deviceId": device_id,
        "roomId": room_id,
        "name": f"Test {device_type}",
        "type": device_type,
        "state": state,
    }


@st.composite
def device_and_valid_command(draw):
    """Generate a device and a valid command that applies to its type."""
    device = draw(device_with_state())
    state_keys = list(device["state"].keys())
    # Pick a non-empty subset of state keys to command
    keys_to_change = draw(
        st.lists(st.sampled_from(state_keys), min_size=1, max_size=len(state_keys), unique=True)
    )
    # Generate new values for each key
    command_params = {}
    for key in keys_to_change:
        if key == "on":
            command_params[key] = draw(st.booleans())
        elif key == "brightness":
            command_params[key] = draw(st.integers(min_value=10, max_value=100))
        elif key == "color":
            command_params[key] = draw(st.from_regex(r"#[0-9a-f]{6}", fullmatch=True))
        elif key == "temp":
            command_params[key] = draw(
                st.floats(min_value=AC_TEMP_MIN, max_value=AC_TEMP_MAX,
                          allow_nan=False, allow_infinity=False)
            )
        elif key == "locked":
            command_params[key] = draw(st.booleans())
        elif key == "open":
            command_params[key] = draw(st.booleans())
        elif key == "speed":
            command_params[key] = draw(
                st.integers(min_value=FAN_SPEED_MIN, max_value=FAN_SPEED_MAX)
            )
    return device, command_params


# ── Property 4: Command state transformation ────────────────────────────────
# **Validates: Requirements 3.3, 5.4**


@given(data=device_and_valid_command())
def test_command_only_changes_commanded_properties(data):
    """Property 4: Applying a command changes only the commanded properties
    and leaves all other properties unchanged.

    **Validates: Requirements 3.3, 5.4**
    """
    device, command_params = data
    original_state = copy.deepcopy(device["state"])

    apply_command_to_device(device, command_params)

    # Commanded properties should have the new values
    for key, value in command_params.items():
        assert device["state"][key] == value, (
            f"Commanded property '{key}' should be {value}, "
            f"got {device['state'][key]}"
        )

    # Non-commanded properties should be unchanged
    for key, value in original_state.items():
        if key not in command_params:
            assert device["state"][key] == value, (
                f"Non-commanded property '{key}' should be {value}, "
                f"got {device['state'][key]}"
            )


# ── Property 6: Simulator drift stays within bounds ─────────────────────────
# **Validates: Requirements 5.5**


@given(
    temp=st.floats(
        min_value=AC_TEMP_MIN, max_value=AC_TEMP_MAX,
        allow_nan=False, allow_infinity=False,
    ),
    n_cycles=st.integers(min_value=1, max_value=200),
)
def test_ac_drift_stays_within_bounds(temp, n_cycles):
    """Property 6 (AC): Applying temperature drift any number of times keeps
    the temperature within [16, 30].

    **Validates: Requirements 5.5**
    """
    device = {
        "deviceId": "test-ac",
        "roomId": "living",
        "name": "Test AC",
        "type": "ac",
        "state": {"on": True, "temp": temp},
    }

    for _ in range(n_cycles):
        apply_drift(device)

    result_temp = device["state"]["temp"]
    assert AC_TEMP_MIN <= result_temp <= AC_TEMP_MAX, (
        f"AC temp {result_temp} out of bounds [{AC_TEMP_MIN}, {AC_TEMP_MAX}] "
        f"after {n_cycles} drift cycles (started at {temp})"
    )


@given(
    speed=st.integers(min_value=FAN_SPEED_MIN, max_value=FAN_SPEED_MAX),
    n_cycles=st.integers(min_value=1, max_value=200),
)
def test_fan_speed_stays_within_bounds(speed, n_cycles):
    """Property 6 (Fan): Fan speed stays within [1, 3] after any drift cycle.

    **Validates: Requirements 5.5**
    """
    device = {
        "deviceId": "test-fan",
        "roomId": "kitchen",
        "name": "Test Fan",
        "type": "fan",
        "state": {"on": True, "speed": speed},
    }

    for _ in range(n_cycles):
        apply_drift(device)

    result_speed = device["state"]["speed"]
    assert FAN_SPEED_MIN <= result_speed <= FAN_SPEED_MAX, (
        f"Fan speed {result_speed} out of bounds [{FAN_SPEED_MIN}, {FAN_SPEED_MAX}] "
        f"after {n_cycles} drift cycles (started at {speed})"
    )
