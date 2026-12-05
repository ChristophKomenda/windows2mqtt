"""Advisory endpoint diagnostics from current observations.

No additional hardware polling, network requests or
operating-system control operations are performed.
"""

import math

from .providers import Sensor


NAMES = {
    "health": "Endpoint health assessment",
    "evidence": "Endpoint diagnostic evidence",
    "action": "Recommended endpoint action",
    "resources": "Resource assessment",
    "storage": "Storage capacity assessment",
    "disk_health": "Physical disk health assessment",
    "thermal": "Observed thermal assessment",
    "battery": "Battery assessment",
    "battery_capacity": "Battery capacity assessment",
    "network": "Observed network assessment",
    "observation_quality": "Observation quality",
}


def numeric(value, minimum, maximum):
    """Accept bounded finite numeric observations."""
    if type(value) not in (int, float):
        return None

    if not minimum <= value <= maximum:
        return None

    if not math.isfinite(value):
        return None

    return float(value)


def evaluate(readings):
    """Evaluate one observation without inventing missing data."""
    data = {
        key: "unknown"
        for key in NAMES
    }

    evidence = []
    actions = []
    observed = 0

    cpu = numeric(
        getattr(readings.get("cpu_usage"), "value", None),
        0, 100,
    )
    memory = numeric(
        getattr(readings.get("memory_usage"), "value", None),
        0, 100,
    )

    # CPU and memory measurements describe instantaneous
    # utilization, not sustained resource pressure.
    resources = [
        value for value in (cpu, memory)
        if value is not None
    ]

    if resources:
        observed += 1

        if any(value >= 95 for value in resources):
            data["resources"] = "high_utilization"
            evidence.append("high_resource_utilization")
            actions.append("review_resource_usage")

        elif cpu is not None and memory is not None:
            data["resources"] = "no_high_utilization_observed"
        else:
            data["resources"] = "partial_observation"

    volumes = []

    for key, sensor in readings.items():
        if (
            key.startswith("volume_")
            and key.endswith("_usage")
        ):
            value = numeric(sensor.value, 0, 100)

            if value is not None:
                volumes.append(value)

    if volumes:
        observed += 1

        if max(volumes) >= 95:
            data["storage"] = "low_available_capacity"
            evidence.append("volume_utilization_at_least_95_pct")
            actions.append("review_available_storage")

        elif max(volumes) >= 85:
            data["storage"] = "capacity_attention"
            evidence.append("volume_utilization_at_least_85_pct")
            actions.append("review_storage_growth")

        else:
            data["storage"] = "no_capacity_issue_observed"

    disk_states = [
        sensor.value.strip().casefold()
        for key, sensor in readings.items()
        if key.startswith("disk_")
        and key.endswith("_health")
        and isinstance(sensor.value, str)
    ]

    known_disk_states = {
        "healthy", "warning", "unhealthy",
    }

    if any(
        state in known_disk_states
        for state in disk_states
    ):
        observed += 1

        if any(
            state in {"warning", "unhealthy"}
            for state in disk_states
        ):
            data["disk_health"] = "attention"
            evidence.append("disk_reports_nonhealthy_status")
            actions.append("review_disk_health_and_backups")

        elif all(
            state == "healthy"
            for state in disk_states
        ):
            data["disk_health"] = "reported_healthy"

        else:
            data["disk_health"] = "partial_observation"

    # Thermal limits differ between hardware models.
    # These are advisory observations, not safety limits.
    temperatures = []

    for key, sensor in readings.items():
        if (
            key.startswith(("hp_", "acpi_", "nvidia_"))
            and sensor.device_class == "temperature"
            and sensor.unit == "°C"
        ):
            value = numeric(sensor.value, -40, 150)

            if value is not None:
                temperatures.append(value)

    if temperatures:
        observed += 1

        if max(temperatures) >= 90:
            data["thermal"] = "high_temperature_observed"
            evidence.append("temperature_at_least_90_c")
            actions.append("review_cooling_and_vendor_limits")
        else:
            data["thermal"] = "no_high_temperature_observed"

    battery = numeric(
        getattr(
            readings.get("battery_level"),
            "value", None,
        ),
        0, 100,
    )

    ac = getattr(
        readings.get("battery_ac"),
        "value", None,
    )

    if battery is not None:
        observed += 1

        if battery <= 15 and ac == "disconnected":
            data["battery"] = "low_charge"
            evidence.append("low_battery_on_dc_power")
            actions.append("consider_connecting_ac_power")

        elif ac == "connected":
            data["battery"] = "ac_connected"

        elif ac == "disconnected":
            data["battery"] = "battery_power"

        else:
            data["battery"] = "power_source_unknown"

    # Pair only capacities belonging to the same battery
    # instance. Never combine unrelated battery devices.
    ratios = []

    for key, sensor in readings.items():
        if not (
            key.startswith("battery_")
            and key.endswith("_full_capacity")
        ):
            continue

        prefix = key.removesuffix("_full_capacity")

        design_sensor = readings.get(
            prefix + "_design_capacity"
        )

        if (
            sensor.unit != "Wh"
            or design_sensor is None
            or design_sensor.unit != "Wh"
        ):
            continue

        full = numeric(sensor.value, 0.001, 10000)
        design = numeric(
            design_sensor.value,
            0.001,
            10000,
        )

        if full is not None and design is not None:
            ratio = full / design * 100

            if 0 < ratio <= 120:
                ratios.append(ratio)

    if ratios:
        observed += 1

        if min(ratios) < 70:
            data["battery_capacity"] = "reduced_capacity"
            evidence.append("reported_capacity_below_70_pct")
            actions.append("review_reported_battery_capacity")
        else:
            data["battery_capacity"] = (
                "no_low_capacity_observed"
            )

    links = [
        sensor.value
        for key, sensor in readings.items()
        if key.startswith("net_")
        and key.endswith("_link")
        and sensor.component == "binary_sensor"
        and sensor.value in ("ON", "OFF")
    ]

    if links:
        observed += 1

        if "ON" in links:
            data["network"] = "active_link_observed"
        else:
            data["network"] = "no_active_link_observed"
            evidence.append("no_active_monitored_link")
            actions.append("review_network_interfaces")

    # Optional or unsupported providers do not count as
    # failed hardware. Unknown is never equated with healthy.
    if observed == 0:
        data["observation_quality"] = "unknown"
    elif observed == 7:
        data["observation_quality"] = "broad_observation"
    else:
        data["observation_quality"] = "partial_observation"

    if evidence:
        data["health"] = "attention"
    elif observed:
        data["health"] = "no_issue_observed"

    if evidence:
        data["evidence"] = "; ".join(evidence)
        data["action"] = "; ".join(
            dict.fromkeys(actions)
        )

    elif observed:
        data["evidence"] = "no_configured_condition_observed"
        data["action"] = "continue_monitoring"

    else:
        data["evidence"] = "insufficient_observations"
        data["action"] = "review_available_providers"

    return data


def intelligence_sensors(readings):
    """Generate additive, independently identified sensors."""
    result = evaluate(readings)

    return [
        Sensor(
            "intelligence_" + key,
            name,
            result[key],
        )
        for key, name in NAMES.items()
    ]


def augment_readings(readings, enabled):
    """Preserve existing measurements and provider identities."""
    result = dict(readings)

    if enabled is not True:
        return result

    # Do not silently overwrite a third-party provider
    # using one of the proposed intelligence identifiers.
    for sensor in intelligence_sensors(readings):
        if sensor.key not in result:
            result[sensor.key] = sensor

    return result
