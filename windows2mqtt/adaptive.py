"""Bounded in-memory endpoint observations.

Advisory diagnostics only. No additional hardware polling,
persistent storage or external dependencies.
"""

from collections import deque
from statistics import median

from .intelligence import numeric
from .providers import Sensor


NAMES = {
    "resource_pressure": "Observed resource pressure",
    "cpu_baseline": "CPU utilization baseline",
    "memory_trend": "Memory utilization trend",
    "thermal_deviation": "Observed thermal deviation",
    "storage_trend": "Storage capacity trend",
    "observation_duration": "Observation duration",
    "baseline_quality": "Adaptive baseline quality",
    "adaptive_assessment": "Adaptive endpoint assessment",
}


def value(readings, key, low, high):
    return numeric(
        getattr(readings.get(key), "value", None),
        low,
        high,
    )


def temperature_values(readings):
    result = {}

    for key, sensor in readings.items():
        if (
            key.startswith(("hp_", "acpi_", "nvidia_"))
            and sensor.device_class == "temperature"
            and sensor.unit == "°C"
        ):
            observed = numeric(
                sensor.value, -40, 150
            )

            if observed is not None:
                result[key] = observed

    return result


def storage_values(readings):
    result = {}

    for key, sensor in readings.items():
        if (
            key.startswith("volume_")
            and key.endswith("_usage")
            and sensor.unit == "%"
        ):
            observed = numeric(
                sensor.value, 0, 100
            )

            if observed is not None:
                result[key] = observed

    return result


class AdaptiveObserver:
    """Independent observation state for one agent."""

    def __init__(self, interval=60):
        self.max_gap = max(300, interval * 3)
        self.samples = deque(maxlen=120)
        self.started_at = None
        self.last_at = None
        self.last_uptime = None
        self.power_source = None

    def reset(self):
        self.samples.clear()
        self.started_at = None
        self.last_at = None
        self.last_uptime = None
        self.power_source = None

    def observe(self, readings, now):
        result = {
            key: "unknown"
            for key in NAMES
        }

        result["cpu_baseline"] = None
        result["observation_duration"] = None

        now = numeric(now, 0, 1e15)

        uptime = value(
            readings, "uptime", 0, 1e12
        )

        power = getattr(
            readings.get("battery_ac"),
            "value", None,
        )

        if power not in (
            "connected", "disconnected"
        ):
            power = None

        if now is None or uptime is None:
            self.reset()
            return result

        if self.last_at is not None:
            elapsed = now - self.last_at
            uptime_delta = uptime - self.last_uptime

            if (
                elapsed <= 0
                or elapsed > self.max_gap
                or uptime_delta < 0
                or abs(uptime_delta - elapsed)
                > max(10, elapsed * 0.25)
                or power != self.power_source
            ):
                self.reset()

        if self.started_at is None:
            self.started_at = now

        self.last_at = now
        self.last_uptime = uptime
        self.power_source = power

        cpu = value(
            readings, "cpu_usage", 0, 100
        )

        memory = value(
            readings, "memory_usage", 0, 100
        )

        temperatures = temperature_values(readings)
        storage = storage_values(readings)

        sample = {
            "at": now,
            "cpu": cpu,
            "memory": memory,
            "temperature": temperatures,
            "storage": storage,
        }

        duration = now - self.started_at

        result["observation_duration"] = round(
            duration / 60, 2
        )

        result["baseline_quality"] = "learning"

        previous = [
            item for item in self.samples
            if now - item["at"] <= 3600
        ]

        findings = []

        # Confirm pressure only when the same resource
        # remains high across consecutive observations.
        recent = (previous + [sample])[-3:]

        if (
            len(recent) == 3
            and recent[-1]["at"] - recent[0]["at"] >= 120
        ):
            pressure = any(
                all(
                    item[key] is not None
                    and item[key] >= 90
                    for item in recent
                )
                for key in ("cpu", "memory")
            )

            if pressure:
                result["resource_pressure"] = (
                    "sustained_high_utilization"
                )

                findings.append("resource_pressure")

            elif all(
                item["cpu"] is not None
                and item["memory"] is not None
                and item["cpu"] < 90
                and item["memory"] < 90
                for item in recent
            ):
                result["resource_pressure"] = (
                    "no_sustained_pressure_observed"
                )

            else:
                result["resource_pressure"] = (
                    "inconclusive"
                )

        elif cpu is not None or memory is not None:
            result["resource_pressure"] = "learning"

        # Baselines exclude the current observation.
        cpu_history = [
            item["cpu"]
            for item in previous
            if item["cpu"] is not None
        ]

        if (
            len(cpu_history) >= 10
            and duration >= 600
            and cpu is not None
        ):
            result["cpu_baseline"] = round(
                median(cpu_history), 2
            )

            result["baseline_quality"] = (
                "cpu_baseline_ready"
            )

        # Compare observations within the same
        # continuous window, not unrelated restarts.
        if (
            duration >= 300
            and previous
            and memory is not None
            and previous[0]["memory"] is not None
            and now - previous[0]["at"] >= 300
        ):
            difference = (
                memory - previous[0]["memory"]
            )

            if difference >= 10:
                result["memory_trend"] = "increasing"
            elif difference <= -10:
                result["memory_trend"] = "decreasing"
            else:
                result["memory_trend"] = "stable_observed"

        # Never combine temperature measurements from
        # different hardware identities.
        deviations = []

        if duration >= 600:
            for key, current in temperatures.items():
                history = [
                    item["temperature"][key]
                    for item in previous
                    if key in item["temperature"]
                ]

                if len(history) >= 10:
                    deviations.append(
                        current - median(history)
                    )

        if deviations:
            if max(deviations) >= 15:
                result["thermal_deviation"] = (
                    "elevated_observation"
                )

                findings.append("thermal_deviation")

            else:
                result["thermal_deviation"] = (
                    "no_elevated_observation"
                )

        # Compare only the same volume identity.
        changes = []

        if (
            duration >= 300
            and previous
            and now - previous[0]["at"] >= 300
        ):
            for key, current in storage.items():
                if key in previous[0]["storage"]:
                    changes.append(
                        current
                        - previous[0]["storage"][key]
                    )

        if changes:
            if max(changes) >= 5:
                result["storage_trend"] = (
                    "utilization_increasing"
                )

                findings.append("storage_growth")

            elif min(changes) <= -5:
                result["storage_trend"] = (
                    "utilization_decreasing"
                )

            else:
                result["storage_trend"] = (
                    "stable_observed"
                )

        if findings:
            result["adaptive_assessment"] = (
                "attention"
            )

        elif (
            result["resource_pressure"]
            == "no_sustained_pressure_observed"
        ):
            result["adaptive_assessment"] = (
                "no_configured_condition_observed"
            )

        elif cpu is not None or memory is not None:
            result["adaptive_assessment"] = "learning"

        self.samples.append(sample)

        return result

    def sensors(self, readings, now):
        result = self.observe(readings, now)

        sensors = []

        for key, name in NAMES.items():
            unit = None

            if key == "cpu_baseline":
                unit = "%"

            elif key == "observation_duration":
                unit = "min"

            sensors.append(
                Sensor(
                    "intelligence_" + key,
                    name,
                    result[key],
                    unit,
                )
            )

        return sensors
