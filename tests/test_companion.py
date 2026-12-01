"""Companion protocol tests without Home Assistant dependencies."""

import importlib.util
import json
from pathlib import Path

import pytest

path = (
    Path(__file__).resolve().parents[1]
    / "custom_components/windows2mqtt/protocol.py"
)

spec = importlib.util.spec_from_file_location(
    "companion_protocol", path
)
protocol = importlib.util.module_from_spec(spec)
spec.loader.exec_module(protocol)

TOPIC = "windows2mqtt/test-device/companion/heartbeat"

DATA = {
    "protocol": 1,
    "device_id": "test-device",
    "agent_version": "0.3.0",
    "sensor_count": 57,
    "interval": 60,
}


def test_valid_heartbeat():
    result = protocol.parse_heartbeat(
        TOPIC, json.dumps(DATA)
    )
    assert result["sensor_count"] == 57
    assert result["agent_version"] == "0.3.0"


@pytest.mark.parametrize("changes", [
    {"protocol": 2},
    {"protocol": True},
    {"device_id": "other-device"},
    {"sensor_count": -1},
    {"sensor_count": True},
    {"interval": 0},
    {"interval": 86401},
    {"agent_version": ""},
])
def test_invalid_heartbeat(changes):
    with pytest.raises(ValueError):
        protocol.parse_heartbeat(
            TOPIC,
            json.dumps({**DATA, **changes}),
        )


def test_invalid_topic():
    with pytest.raises(ValueError):
        protocol.parse_heartbeat(
            "unrelated/topic",
            json.dumps(DATA),
        )


def test_invalid_json():
    with pytest.raises(ValueError):
        protocol.parse_heartbeat(TOPIC, "invalid")


def test_oversized_payload():
    with pytest.raises(ValueError):
        protocol.parse_heartbeat(TOPIC, "x" * 16385)
