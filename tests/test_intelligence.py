import pytest

from windows2mqtt.agent import discovery
from windows2mqtt.providers import Sensor
from windows2mqtt.intelligence import (
    NAMES,
    augment_readings,
    evaluate,
    intelligence_sensors,
    numeric,
)


def observations(*sensors):
    return {sensor.key: sensor for sensor in sensors}


def test_missing_observations():
    result = evaluate({})

    assert result["health"] == "unknown"
    assert result["observation_quality"] == "unknown"


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        None,
        "90",
        float("nan"),
        float("inf"),
        float("-inf"),
        -1,
        101,
        10**400,
    ],
)
def test_invalid_numeric_observations(value):
    assert numeric(value, 0, 100) is None


def test_resource_attention():
    readings = observations(
        Sensor("cpu_usage", "CPU", 98, "%"),
        Sensor("memory_usage", "RAM", 40, "%"),
    )

    result = evaluate(readings)

    assert result["resources"] == "high_utilization"
    assert result["health"] == "attention"
    assert "review_resource_usage" in result["action"]


def test_normal_resource_observation():
    result = evaluate(observations(
        Sensor("cpu_usage", "CPU", 30, "%"),
        Sensor("memory_usage", "RAM", 40, "%"),
    ))

    assert result["health"] == "no_issue_observed"
    assert result["observation_quality"] == "partial_observation"


def test_partial_resource_observation():
    result = evaluate(observations(
        Sensor("cpu_usage", "CPU", 30, "%"),
    ))

    assert result["resources"] == "partial_observation"


@pytest.mark.parametrize(
    "usage,expected",
    [
        (30, "no_capacity_issue_observed"),
        (85, "capacity_attention"),
        (95, "low_available_capacity"),
    ],
)
def test_storage_capacity(usage, expected):
    result = evaluate(observations(
        Sensor("volume_123_usage", "Volume", usage, "%"),
    ))

    assert result["storage"] == expected


def test_reported_disk_warning():
    result = evaluate(observations(
        Sensor("disk_123_health", "Disk", "Warning"),
    ))

    assert result["disk_health"] == "attention"
    assert result["health"] == "attention"


def test_reported_disk_healthy():
    result = evaluate(observations(
        Sensor("disk_123_health", "Disk", "Healthy"),
    ))

    assert result["disk_health"] == "reported_healthy"


def test_unknown_disk_health():
    result = evaluate(observations(
        Sensor("disk_123_health", "Disk", "Unknown"),
    ))

    assert result["disk_health"] == "unknown"
    assert result["health"] == "unknown"


def test_high_observed_temperature():
    result = evaluate(observations(
        Sensor(
            "nvidia_123_temperature",
            "GPU",
            95,
            "°C",
            "temperature",
        ),
    ))

    assert result["thermal"] == "high_temperature_observed"
    assert result["health"] == "attention"


def test_unrelated_temperature_ignored():
    result = evaluate(observations(
        Sensor("room", "Room", 95, "°C", "temperature"),
    ))

    assert result["thermal"] == "unknown"


def test_low_battery_on_dc():
    result = evaluate(observations(
        Sensor("battery_level", "Battery", 10, "%"),
        Sensor("battery_ac", "AC", "disconnected"),
    ))

    assert result["battery"] == "low_charge"
    assert result["health"] == "attention"


def test_low_battery_on_ac():
    result = evaluate(observations(
        Sensor("battery_level", "Battery", 10, "%"),
        Sensor("battery_ac", "AC", "connected"),
    ))

    assert result["battery"] == "ac_connected"


def test_missing_power_source():
    result = evaluate(observations(
        Sensor("battery_level", "Battery", 10, "%"),
    ))

    assert result["battery"] == "power_source_unknown"


def test_battery_capacity_pairing():
    result = evaluate(observations(
        Sensor("battery_a_full_capacity", "Full", 30, "Wh"),
        Sensor("battery_a_design_capacity", "Design", 60, "Wh"),
    ))

    assert result["battery_capacity"] == "reduced_capacity"


def test_unrelated_batteries_not_combined():
    result = evaluate(observations(
        Sensor("battery_a_full_capacity", "Full", 30, "Wh"),
        Sensor("battery_b_design_capacity", "Design", 60, "Wh"),
    ))

    assert result["battery_capacity"] == "unknown"


def test_battery_capacity_unit_validation():
    result = evaluate(observations(
        Sensor("battery_a_full_capacity", "Full", 30, "mWh"),
        Sensor("battery_a_design_capacity", "Design", 60, "Wh"),
    ))

    assert result["battery_capacity"] == "unknown"


@pytest.mark.parametrize(
    "values,expected",
    [
        (["ON"], "active_link_observed"),
        (["OFF"], "no_active_link_observed"),
        (["OFF", "ON"], "active_link_observed"),
    ],
)
def test_network_observation(values, expected):
    readings = observations(*[
        Sensor(
            f"net_{i}_link",
            "Network",
            value,
            component="binary_sensor",
        )
        for i, value in enumerate(values)
    ])

    assert evaluate(readings)["network"] == expected


def test_network_missing():
    assert evaluate({})["network"] == "unknown"


def test_intelligence_sensor_count():
    sensors = intelligence_sensors({})

    assert len(sensors) == 11
    assert len({sensor.key for sensor in sensors}) == 11
    assert all(
        sensor.key.startswith("intelligence_")
        for sensor in sensors
    )


def test_intelligence_disabled_preserves_readings():
    readings = observations(
        Sensor("cpu_usage", "CPU", 20, "%"),
    )

    assert augment_readings(readings, False) == readings


def test_intelligence_enabled_is_additive():
    readings = observations(
        Sensor("cpu_usage", "CPU", 20, "%"),
    )

    extended = augment_readings(readings, True)

    assert len(extended) == len(readings) + len(NAMES)

    for key, value in readings.items():
        assert extended[key] is value


def test_existing_provider_collision_preserved():
    sensor = Sensor(
        "intelligence_health",
        "Existing plugin",
        "plugin_value",
    )

    readings = observations(sensor)
    result = augment_readings(readings, True)

    assert result[sensor.key] is sensor


def test_legacy_discovery_identity_preserved():
    readings = observations(
        Sensor("cpu_usage", "CPU", 20, "%"),
    )

    device = {"identifiers": ["windows2mqtt_test"]}
    base = "windows2mqtt/test"

    before = discovery(
        readings["cpu_usage"], device, base, 60
    )

    extended = augment_readings(readings, True)

    after = discovery(
        extended["cpu_usage"], device, base, 60
    )

    assert before == after


def test_new_discovery_identity():
    extended = augment_readings({}, True)

    result = discovery(
        extended["intelligence_health"],
        {"identifiers": ["windows2mqtt_test"]},
        "windows2mqtt/test",
        60,
    )

    assert result["unique_id"] == (
        "windows2mqtt_test_intelligence_health"
    )

    assert result["state_topic"] == (
        "windows2mqtt/test/state/intelligence_health"
    )

    assert "state_class" not in result


def test_multiple_observations_have_no_shared_state():
    first = evaluate(observations(
        Sensor("cpu_usage", "CPU", 99, "%"),
    ))

    second = evaluate({})

    assert first["health"] == "attention"
    assert second["health"] == "unknown"


def test_all_observation_groups():
    result = evaluate(observations(
        Sensor("cpu_usage", "CPU", 20, "%"),
        Sensor("memory_usage", "RAM", 40, "%"),
        Sensor("volume_a_usage", "Volume", 30, "%"),
        Sensor("disk_a_health", "Disk", "Healthy"),
        Sensor(
            "hp_a", "Temperature", 40,
            "°C", "temperature",
        ),
        Sensor("battery_level", "Battery", 80, "%"),
        Sensor("battery_ac", "AC", "connected"),
        Sensor("battery_a_full_capacity", "Full", 60, "Wh"),
        Sensor("battery_a_design_capacity", "Design", 60, "Wh"),
        Sensor(
            "net_a_link", "Network", "ON",
            component="binary_sensor",
        ),
    ))

    assert result["observation_quality"] == "broad_observation"
    assert result["health"] == "no_issue_observed"
