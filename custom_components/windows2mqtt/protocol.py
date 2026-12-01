"""Validate the public companion MQTT protocol."""

import json
import re

DEVICE_ID = re.compile(r"[a-zA-Z0-9_-]{8,64}")


def valid_device_id(value):
    return isinstance(value, str) and bool(DEVICE_ID.fullmatch(value))


def parse_heartbeat(topic, payload):
    """Validate a heartbeat without trusting arbitrary MQTT input."""
    if len(payload) > 16384:
        raise ValueError("Payload too large")

    parts = topic.split("/")

    if (
        len(parts) != 4
        or parts[0] != "windows2mqtt"
        or parts[2:] != ["companion", "heartbeat"]
        or not valid_device_id(parts[1])
    ):
        raise ValueError("Invalid heartbeat topic")

    data = json.loads(payload)

    if not isinstance(data, dict):
        raise ValueError("Invalid heartbeat payload")

    if type(data.get("protocol")) is not int or data["protocol"] != 1:
        raise ValueError("Unsupported protocol")

    if data.get("device_id") != parts[1]:
        raise ValueError("Device identity mismatch")

    version = data.get("agent_version")
    count = data.get("sensor_count")
    interval = data.get("interval")

    if not isinstance(version, str) or not 1 <= len(version) <= 64:
        raise ValueError("Invalid agent version")

    if type(count) is not int or not 0 <= count <= 100000:
        raise ValueError("Invalid sensor count")

    if type(interval) is not int or not 15 <= interval <= 86400:
        raise ValueError("Invalid interval")

    return {
        "device_id": parts[1],
        "agent_version": version,
        "sensor_count": count,
        "interval": interval,
    }
