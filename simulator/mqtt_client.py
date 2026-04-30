"""MQTT client factory for the IoT Home Simulator.

Creates per-device MQTT connections to AWS IoT Core using X.509
certificate-based mutual TLS authentication via the awsiotsdk library.
"""

from awsiot import mqtt_connection_builder


def create_mqtt_connection(device_id, endpoint, cert_dir):
    """Create an MQTT connection for a single device using X.509 certificates.

    Args:
        device_id: The unique device identifier (e.g., "l1", "b3").
        endpoint: The AWS IoT Core endpoint URL.
        cert_dir: Path to the directory containing certificate files.

    Returns:
        An ``awscrt.mqtt.Connection`` instance ready to call ``.connect()``.
    """
    return mqtt_connection_builder.mtls_from_path(
        endpoint=endpoint,
        cert_filepath=f"{cert_dir}/{device_id}.cert.pem",
        pri_key_filepath=f"{cert_dir}/{device_id}.private.key",
        ca_filepath=f"{cert_dir}/AmazonRootCA1.pem",
        client_id=device_id,
        clean_session=False,
        keep_alive_secs=30,
    )
