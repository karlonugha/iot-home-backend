"""IoT Home Device Simulator — main entry point.

Connects all 16 virtual devices to AWS IoT Core via MQTT, publishes
periodic telemetry, and responds to incoming commands.
"""

import copy
import json
import logging
import os
import sys
import time

from dotenv import load_dotenv

from simulator.devices import DEVICES
from simulator.device_behavior import apply_command_to_device, apply_drift
from simulator.mqtt_client import create_mqtt_connection

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("simulator")

# ── Configuration ────────────────────────────────────────────────────────────

load_dotenv()

DEFAULT_TELEMETRY_INTERVAL_MS = 30_000
MAX_BACKOFF_SECS = 60


def _get_config():
    """Load and validate configuration from environment variables."""
    endpoint = os.environ.get("IOT_ENDPOINT")
    cert_dir = os.environ.get("CERT_DIR")
    interval_ms = int(
        os.environ.get("TELEMETRY_INTERVAL_MS", DEFAULT_TELEMETRY_INTERVAL_MS)
    )

    if not endpoint:
        logger.error("IOT_ENDPOINT environment variable is required")
        sys.exit(1)
    if not cert_dir:
        logger.error("CERT_DIR environment variable is required")
        sys.exit(1)

    return endpoint, cert_dir, interval_ms


# ── Certificate validation ───────────────────────────────────────────────────


def _validate_certs(cert_dir, device_id):
    """Check that all required certificate files exist for a device."""
    required = [
        f"{cert_dir}/{device_id}.cert.pem",
        f"{cert_dir}/{device_id}.private.key",
        f"{cert_dir}/AmazonRootCA1.pem",
    ]
    for path in required:
        if not os.path.isfile(path):
            logger.error("Certificate file not found: %s", path)
            sys.exit(1)


# ── Telemetry helpers ────────────────────────────────────────────────────────


def _build_telemetry_payload(device):
    """Build a telemetry JSON payload for a device."""
    return json.dumps(
        {
            "deviceId": device["deviceId"],
            "roomId": device["roomId"],
            "type": device["type"],
            "timestamp": int(time.time() * 1000),
            "state": device["state"],
        }
    )


def _publish_telemetry(connection, device):
    """Publish a telemetry message for a device."""
    topic = f"home/devices/{device['deviceId']}/telemetry"
    payload = _build_telemetry_payload(device)
    connection.publish(topic=topic, payload=payload, qos=1)
    logger.debug("Published telemetry for %s", device["deviceId"])


# ── Command handling ─────────────────────────────────────────────────────────


def _make_command_callback(device, connection):
    """Create a callback for incoming commands on a device's command topic."""

    def on_command(topic, payload, **kwargs):
        try:
            message = json.loads(payload)
            params = message.get("params", {})
            if not params:
                logger.warning(
                    "Empty params in command for %s", device["deviceId"]
                )
                return
            apply_command_to_device(device, params)
            logger.info(
                "Applied command to %s: %s", device["deviceId"], params
            )
            # Publish updated telemetry within 1 second
            _publish_telemetry(connection, device)
        except (json.JSONDecodeError, KeyError) as exc:
            logger.warning(
                "Invalid command for %s: %s", device["deviceId"], exc
            )

    return on_command


# ── Connection management ────────────────────────────────────────────────────


def _connect_device(device, endpoint, cert_dir):
    """Connect a single device with exponential backoff on failure.

    Returns:
        The MQTT connection object, or None if connection ultimately fails.
    """
    device_id = device["deviceId"]
    _validate_certs(cert_dir, device_id)

    backoff = 1
    while True:
        try:
            conn = create_mqtt_connection(device_id, endpoint, cert_dir)
            connect_future = conn.connect()
            connect_future.result(timeout=10)
            logger.info("Connected device %s", device_id)
            return conn
        except Exception as exc:
            logger.warning(
                "Connection failed for %s (retry in %ds): %s",
                device_id,
                backoff,
                exc,
            )
            time.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECS)


# ── Main loop ────────────────────────────────────────────────────────────────


def main():
    """Run the device simulator."""
    endpoint, cert_dir, interval_ms = _get_config()
    interval_secs = interval_ms / 1000.0

    # Deep-copy device definitions so we can mutate state freely
    devices = copy.deepcopy(DEVICES)
    connections = {}

    # Connect all devices
    for device in devices:
        conn = _connect_device(device, endpoint, cert_dir)
        connections[device["deviceId"]] = conn

        # Subscribe to command topic
        command_topic = f"home/devices/{device['deviceId']}/command"
        callback = _make_command_callback(device, conn)
        conn.subscribe(topic=command_topic, qos=1, callback=callback)
        logger.info("Subscribed %s to %s", device["deviceId"], command_topic)

    logger.info(
        "All %d devices connected. Telemetry interval: %dms",
        len(devices),
        interval_ms,
    )

    # Periodic telemetry loop
    try:
        while True:
            for device in devices:
                apply_drift(device)
                conn = connections[device["deviceId"]]
                _publish_telemetry(conn, device)
            time.sleep(interval_secs)
    except KeyboardInterrupt:
        logger.info("Shutting down simulator...")
        for conn in connections.values():
            conn.disconnect()
        logger.info("All devices disconnected.")


if __name__ == "__main__":
    main()
