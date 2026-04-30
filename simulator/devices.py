"""Device definitions for the IoT Home Simulator.

These definitions mirror the frontend's initialRooms data in
home-automation-app/src/store/useHomeStore.js. Each device includes
a deviceId, roomId, name, type, and initial state properties.
"""

DEVICES = [
    # ── Living Room ──────────────────────────────────────────────────────
    {
        "deviceId": "l1",
        "roomId": "living",
        "name": "Main Light",
        "type": "light",
        "state": {"on": True, "brightness": 80, "color": "#ffd700"},
    },
    {
        "deviceId": "l2",
        "roomId": "living",
        "name": "Floor Lamp",
        "type": "light",
        "state": {"on": False, "brightness": 60, "color": "#ffffff"},
    },
    {
        "deviceId": "l3",
        "roomId": "living",
        "name": "Smart TV",
        "type": "tv",
        "state": {"on": True},
    },
    {
        "deviceId": "l4",
        "roomId": "living",
        "name": "AC Unit",
        "type": "ac",
        "state": {"on": True, "temp": 22},
    },
    {
        "deviceId": "l5",
        "roomId": "living",
        "name": "Smart Speaker",
        "type": "speaker",
        "state": {"on": True},
    },
    # ── Bedroom ──────────────────────────────────────────────────────────
    {
        "deviceId": "b1",
        "roomId": "bedroom",
        "name": "Ceiling Light",
        "type": "light",
        "state": {"on": False, "brightness": 50, "color": "#ffd700"},
    },
    {
        "deviceId": "b2",
        "roomId": "bedroom",
        "name": "Bedside Lamp",
        "type": "light",
        "state": {"on": True, "brightness": 30, "color": "#ff8c00"},
    },
    {
        "deviceId": "b3",
        "roomId": "bedroom",
        "name": "AC Unit",
        "type": "ac",
        "state": {"on": False, "temp": 20},
    },
    {
        "deviceId": "b4",
        "roomId": "bedroom",
        "name": "Smart Lock",
        "type": "lock",
        "state": {"locked": True},
    },
    # ── Kitchen ──────────────────────────────────────────────────────────
    {
        "deviceId": "k1",
        "roomId": "kitchen",
        "name": "Ceiling Light",
        "type": "light",
        "state": {"on": True, "brightness": 100, "color": "#ffffff"},
    },
    {
        "deviceId": "k2",
        "roomId": "kitchen",
        "name": "Smart Plug",
        "type": "plug",
        "state": {"on": True},
    },
    {
        "deviceId": "k3",
        "roomId": "kitchen",
        "name": "Exhaust Fan",
        "type": "fan",
        "state": {"on": False, "speed": 2},
    },
    # ── Garage ───────────────────────────────────────────────────────────
    {
        "deviceId": "g1",
        "roomId": "garage",
        "name": "Garage Light",
        "type": "light",
        "state": {"on": False, "brightness": 100, "color": "#ffffff"},
    },
    {
        "deviceId": "g2",
        "roomId": "garage",
        "name": "Garage Door",
        "type": "door",
        "state": {"open": False},
    },
    {
        "deviceId": "g3",
        "roomId": "garage",
        "name": "Security Cam",
        "type": "camera",
        "state": {"on": True},
    },
]

# Convenience lookups
DEVICE_BY_ID = {d["deviceId"]: d for d in DEVICES}
ROOM_IDS = sorted({d["roomId"] for d in DEVICES})
