"""Regression tests for endpoint quality boundaries."""

import importlib.util
import os
from pathlib import Path

import pytest

from windows2mqtt.agent import (
    discovery,
    state_payload,
)

from windows2mqtt.history import (
    record,
    safe_database_path,
)

from windows2mqtt.providers import Sensor


@pytest.mark.parametrize(
    "value",
    [
        None,
        "unknown",
        "invalid",
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
        10**400,
    ],
)
def test_invalid_numeric_state(value):
    sensor = Sensor(
        "numeric",
        "Numeric",
        value,
        "%",
    )

    assert state_payload(sensor) == "None"


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, "0"),
        (23, "23"),
        (12.5, "12.5"),
        (-1.5, "-1.5"),
    ],
)
def test_valid_numeric_state(value, expected):
    sensor = Sensor(
        "numeric",
        "Numeric",
        value,
        "%",
    )

    assert state_payload(sensor) == expected


def test_advisory_state_preserved():
    sensor = Sensor(
        "health",
        "Health",
        "no_issue_observed",
    )

    assert state_payload(sensor) == (
        "no_issue_observed"
    )


def test_binary_state_preserved():
    sensor = Sensor(
        "link",
        "Link",
        "ON",
        component="binary_sensor",
    )

    assert state_payload(sensor) == "ON"


def test_legacy_discovery_unchanged():
    sensor = Sensor(
        "cpu_usage",
        "CPU",
        20,
        "%",
    )

    result = discovery(
        sensor,
        {"identifiers": ["windows2mqtt_test"]},
        "windows2mqtt/test",
        60,
    )

    assert result["unique_id"] == (
        "windows2mqtt_test_cpu_usage"
    )

    assert result["state_topic"] == (
        "windows2mqtt/test/state/cpu_usage"
    )

    assert result["expire_after"] == 360


def test_new_database_path(tmp_path):
    assert safe_database_path(
        tmp_path / "history.sqlite3"
    )


def test_existing_database_path(tmp_path):
    path = tmp_path / "history.sqlite3"

    path.write_bytes(b"test")

    assert safe_database_path(path)


def test_directory_as_database_rejected(tmp_path):
    path = tmp_path / "history.sqlite3"

    path.mkdir()

    assert not safe_database_path(path)


def test_directory_as_sidecar_rejected(tmp_path):
    path = tmp_path / "history.sqlite3"

    (tmp_path / "history.sqlite3-wal").mkdir()

    assert not safe_database_path(path)


def test_symlink_database_rejected(tmp_path):
    target = tmp_path / "target"

    target.write_bytes(b"protected")

    path = tmp_path / "history.sqlite3"

    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip(
            "Symlinks unavailable on this system"
        )

    assert not safe_database_path(path)
    assert target.read_bytes() == b"protected"


def test_hardlinked_database_rejected(tmp_path):
    target = tmp_path / "target"

    target.write_bytes(b"protected")

    path = tmp_path / "history.sqlite3"

    try:
        os.link(target, path)
    except OSError:
        pytest.skip(
            "Hardlinks unavailable on this system"
        )

    assert not safe_database_path(path)
    assert target.read_bytes() == b"protected"


def test_database_failure_remains_optional(tmp_path):
    path = tmp_path / "history.sqlite3"

    path.mkdir()

    result = record(
        path,
        "endpoint-test",
        "session-test",
        "attention",
        1000,
        150,
    )

    assert result["history_quality"] == "unavailable"


def test_missing_parent_rejected(tmp_path):
    path = (
        tmp_path
        / "missing"
        / "history.sqlite3"
    )

    assert not safe_database_path(path)


def load_dashboard():
    path = (
        Path(__file__).resolve().parents[1]
        / "custom_components"
        / "windows2mqtt"
        / "dashboard.py"
    )

    spec = importlib.util.spec_from_file_location(
        "quality_dashboard",
        path,
    )

    module = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    return module


def test_reserved_mqtt_companion_key_rejected():
    dashboard = load_dashboard()

    device = {
        "identity": "endpoint-test",
        "entry_id": "native-entry",
        "native_device_id": "native-device",
        "mqtt_device_id": "mqtt-device",
    }

    registry = [{
        "entity_id": "sensor.fake_heartbeat",
        "unique_id": (
            "windows2mqtt_endpoint-test_"
            "companion_heartbeat"
        ),
        "platform": "mqtt",
        "device_id": "mqtt-device",
        "config_entry_id": "mqtt-entry",
    }]

    assert not dashboard.resolve_entities(
        device, registry
    )


def test_unknown_intelligence_key_rejected():
    dashboard = load_dashboard()

    device = {
        "identity": "endpoint-test",
        "entry_id": "native-entry",
        "native_device_id": "native-device",
        "mqtt_device_id": "mqtt-device",
    }

    registry = [{
        "entity_id": "sensor.unexpected",
        "unique_id": (
            "windows2mqtt_endpoint-test_"
            "intelligence_unexpected"
        ),
        "platform": "mqtt",
        "device_id": "mqtt-device",
        "config_entry_id": "mqtt-entry",
    }]

    assert not dashboard.resolve_entities(
        device, registry
    )
