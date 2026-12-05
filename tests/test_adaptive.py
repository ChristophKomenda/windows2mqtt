import pytest

from windows2mqtt.adaptive import (
    AdaptiveObserver,
    NAMES,
)

from windows2mqtt.providers import Sensor


def readings(
    uptime=1000,
    cpu=20,
    memory=40,
    temperature=45,
    storage=30,
    power="connected",
):
    values = [
        Sensor("uptime", "Uptime", uptime, "s"),
        Sensor("cpu_usage", "CPU", cpu, "%"),
        Sensor("memory_usage", "RAM", memory, "%"),
        Sensor(
            "hp_cpu", "Temperature", temperature,
            "°C", "temperature",
        ),
        Sensor("volume_a_usage", "Storage", storage, "%"),
        Sensor("battery_ac", "AC", power),
    ]

    return {item.key: item for item in values}


def observe(observer, now, **changes):
    uptime = changes.pop("uptime", 1000 + now)

    return observer.observe(
        readings(uptime=uptime, **changes),
        now,
    )


def test_initial_observation():
    observer = AdaptiveObserver()

    result = observe(observer, 0)

    assert result["baseline_quality"] == "learning"
    assert result["cpu_baseline"] is None
    assert result["observation_duration"] == 0


def test_missing_uptime():
    observer = AdaptiveObserver()

    observe(observer, 0)
    result = observer.observe({}, 60)

    assert result["adaptive_assessment"] == "unknown"
    assert not observer.samples


def test_cpu_baseline():
    observer = AdaptiveObserver()

    for index in range(10):
        observe(observer, index * 60, cpu=20)

    result = observe(observer, 600, cpu=95)

    assert result["cpu_baseline"] == 20
    assert result["baseline_quality"] == "cpu_baseline_ready"


def test_current_sample_excluded():
    observer = AdaptiveObserver()

    for index in range(10):
        observe(observer, index * 60, cpu=20)

    result = observe(observer, 600, cpu=100)

    assert result["cpu_baseline"] == 20


def test_sustained_cpu_pressure():
    observer = AdaptiveObserver()

    for now in (0, 60, 120):
        result = observe(observer, now, cpu=95)

    assert result["resource_pressure"] == (
        "sustained_high_utilization"
    )

    assert result["adaptive_assessment"] == "attention"


def test_sustained_memory_pressure():
    observer = AdaptiveObserver()

    for now in (0, 60, 120):
        result = observe(observer, now, memory=95)

    assert result["resource_pressure"] == (
        "sustained_high_utilization"
    )


def test_single_spike_not_sustained():
    observer = AdaptiveObserver()

    observe(observer, 0)
    observe(observer, 60)

    result = observe(observer, 120, cpu=99)

    assert result["resource_pressure"] == "inconclusive"


def test_normal_resource_window():
    observer = AdaptiveObserver()

    for now in (0, 60, 120):
        result = observe(observer, now)

    assert result["resource_pressure"] == (
        "no_sustained_pressure_observed"
    )


def test_missing_resource_not_healthy():
    observer = AdaptiveObserver()

    for now in (0, 60, 120):
        result = observe(observer, now, memory=None)

    assert result["resource_pressure"] == "inconclusive"


def test_memory_increasing():
    observer = AdaptiveObserver()

    for now in range(0, 300, 60):
        observe(observer, now, memory=30)

    result = observe(observer, 300, memory=45)

    assert result["memory_trend"] == "increasing"


def test_memory_decreasing():
    observer = AdaptiveObserver()

    for now in range(0, 300, 60):
        observe(observer, now, memory=60)

    result = observe(observer, 300, memory=40)

    assert result["memory_trend"] == "decreasing"


def test_storage_growth():
    observer = AdaptiveObserver()

    for now in range(0, 300, 60):
        observe(observer, now)

    result = observe(observer, 300, storage=36)

    assert result["storage_trend"] == (
        "utilization_increasing"
    )


def test_thermal_deviation():
    observer = AdaptiveObserver()

    for index in range(10):
        observe(observer, index * 60)

    result = observe(
        observer, 600, temperature=65
    )

    assert result["thermal_deviation"] == (
        "elevated_observation"
    )


def test_different_thermal_identity_not_compared():
    observer = AdaptiveObserver()

    for index in range(10):
        observe(observer, index * 60)

    data = readings(
        uptime=1600, temperature=65
    )

    del data["hp_cpu"]

    data["hp_other"] = Sensor(
        "hp_other", "Other temperature",
        65, "°C", "temperature",
    )

    result = observer.observe(data, 600)

    assert result["thermal_deviation"] == "unknown"


@pytest.mark.parametrize(
    "now,uptime,power",
    [
        (400, 1400, "connected"),
        (60, 5, "connected"),
        (60, 1001, "connected"),
        (60, 1060, "disconnected"),
        (0, 1000, "connected"),
    ],
)
def test_discontinuity_resets_baseline(
    now, uptime, power
):
    observer = AdaptiveObserver()

    observe(observer, 0)

    result = observe(
        observer, now,
        uptime=uptime, power=power,
    )

    assert len(observer.samples) == 1
    assert result["observation_duration"] == 0
    assert result["cpu_baseline"] is None


def test_bounded_observation_storage():
    observer = AdaptiveObserver()

    for index in range(200):
        observe(observer, index * 60)

    assert len(observer.samples) == 120


def test_independent_observers():
    first = AdaptiveObserver()
    second = AdaptiveObserver()

    observe(first, 0)

    assert len(first.samples) == 1
    assert not second.samples


def test_invalid_timestamp():
    observer = AdaptiveObserver()

    result = observe(observer, 0)
    assert result["observation_duration"] == 0

    result = observer.observe(
        readings(), float("nan")
    )

    assert result["adaptive_assessment"] == "unknown"
    assert not observer.samples


def test_sensor_count_and_identity():
    observer = AdaptiveObserver()

    sensors = observer.sensors(readings(), 0)

    assert len(sensors) == len(NAMES) == 8

    assert len({
        sensor.key for sensor in sensors
    }) == 8

    assert all(
        sensor.key.startswith("intelligence_")
        for sensor in sensors
    )


def test_explicit_reset():
    observer = AdaptiveObserver()

    observe(observer, 0)
    observer.reset()

    assert observer.last_at is None
    assert observer.started_at is None
    assert not observer.samples
