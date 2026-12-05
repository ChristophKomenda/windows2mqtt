"""Build advisory dashboards from verified entity identities."""

import re
from collections import Counter


DEVICE_ID = re.compile(r"[a-zA-Z0-9_-]{8,64}")
ENTITY_ID = re.compile(r"[a-z_]+\.[a-z0-9_]+")


FOUNDATION = (
    "health",
    "evidence",
    "action",
    "resources",
    "storage",
    "disk_health",
    "thermal",
    "battery",
    "battery_capacity",
    "network",
    "observation_quality",
)

ADAPTIVE = (
    "resource_pressure",
    "cpu_baseline",
    "memory_trend",
    "thermal_deviation",
    "storage_trend",
    "observation_duration",
    "baseline_quality",
    "adaptive_assessment",
)

HISTORY = (
    "history_quality",
    "history_samples",
    "attention_share",
    "health_recoveries",
    "collection_duration",
    "collection_baseline",
    "collection_assessment",
)

COMPANION = {
    "agent_version": "sensor",
    "sensor_count": "sensor",
    "last_heartbeat": "sensor",
    "heartbeat": "binary_sensor",
}


def visible(row):
    """Exclude hidden, disabled and malformed registry entries."""
    entity = row.get("entity_id")

    return (
        isinstance(entity, str)
        and bool(ENTITY_ID.fullmatch(entity))
        and not row.get("disabled")
        and not row.get("hidden")
    )


def resolve_entities(device, registry):
    """Use exact registry identifiers, never display-name matching."""
    identity = device["identity"]

    if not DEVICE_ID.fullmatch(identity):
        return {}

    native_device = device.get("native_device_id")
    mqtt_device = device.get("mqtt_device_id")
    entry_id = device["entry_id"]

    result = {}
    candidates = []

    for row in registry:
        if not visible(row):
            continue

        unique_id = row.get("unique_id")
        entity_id = row["entity_id"]

        if not isinstance(unique_id, str):
            continue

        domain = entity_id.split(".", 1)[0]

        if (
            row.get("platform") == "windows2mqtt"
            and native_device is not None
            and row.get("device_id") == native_device
            and row.get("config_entry_id") == entry_id
        ):
            for key, expected_domain in COMPANION.items():
                if (
                    domain == expected_domain
                    and unique_id
                    == f"{identity}_companion_{key}"
                ):
                    candidates.append(
                        ("companion_" + key, entity_id)
                    )

        elif (
            row.get("platform") == "mqtt"
            and mqtt_device is not None
            and row.get("device_id") == mqtt_device
        ):
            prefix = f"windows2mqtt_{identity}_"

            if not unique_id.startswith(prefix):
                continue

            key = unique_id[len(prefix):]

            if (
                domain == "sensor"
                and key in {
                    "intelligence_" + name
                    for name in FOUNDATION + ADAPTIVE + HISTORY
                }
            ):
                candidates.append((key, entity_id))

            elif (
                domain in ("sensor", "binary_sensor")
                and not key.startswith(
                    ("intelligence_", "companion_")
                )
                and re.fullmatch(
                    r"[a-zA-Z0-9_-]{1,160}",
                    key,
                )
            ):
                candidates.append((key, entity_id))

    counts = Counter(key for key, _ in candidates)
    entities = Counter(entity for _, entity in candidates)

    for key, entity in candidates:
        # Ambiguous registry records are not selected.
        if counts[key] == 1 and entities[entity] == 1:
            result[key] = entity

    return result


def entity_card(title, mapping, keys):
    entities = [
        mapping[key]
        for key in keys
        if key in mapping
    ]

    if not entities:
        return None

    return {
        "type": "entities",
        "title": title,
        "show_header_toggle": False,
        "entities": entities,
    }


def history_card(title, mapping, keys):
    entities = [
        mapping[key]
        for key in keys
        if key in mapping
    ]

    if not entities:
        return None

    return {
        "type": "history-graph",
        "title": title,
        "hours_to_show": 24,
        "entities": entities,
    }


def markdown(content):
    return {
        "type": "markdown",
        "content": content,
    }


def device_cards(mapping):
    """Present evidence in a See / Understand / Act hierarchy."""
    cards = [
        markdown(
            "## See. Understand. Act.\n\n"
            "Advisory endpoint diagnostics. "
            "Missing observations are not evidence "
            "of healthy hardware."
        ),
        entity_card(
            "See — Endpoint health",
            mapping,
            (
                "intelligence_health",
                "intelligence_adaptive_assessment",
                "intelligence_observation_quality",
                "companion_heartbeat",
                "companion_last_heartbeat",
            ),
        ),
        entity_card(
            "See — Current resources",
            mapping,
            (
                "cpu_usage",
                "memory_usage",
                "memory_available",
                "battery_level",
                "battery_ac_binary",
                "uptime",
            ),
        ),
        entity_card(
            "Understand — Diagnostic assessments",
            mapping,
            tuple(
                "intelligence_" + key
                for key in FOUNDATION
                if key not in (
                    "health",
                    "action",
                    "evidence",
                    "observation_quality",
                )
            ),
        ),
        entity_card(
            "Understand — Adaptive observations",
            mapping,
            tuple(
                "intelligence_" + key
                for key in ADAPTIVE
            ),
        ),
        entity_card(
            "Understand — Historical observations",
            mapping,
            tuple(
                "intelligence_" + key
                for key in HISTORY
            ),
        ),
        history_card(
            "Resource observations",
            mapping,
            (
                "cpu_usage",
                "memory_usage",
                "intelligence_cpu_baseline",
            ),
        ),
        history_card(
            "Collection duration",
            mapping,
            (
                "intelligence_collection_duration",
                "intelligence_collection_baseline",
            ),
        ),
        entity_card(
            "Act — Evidence and suggested next step",
            mapping,
            (
                "intelligence_evidence",
                "intelligence_action",
            ),
        ),
        entity_card(
            "Agent diagnostics",
            mapping,
            (
                "companion_agent_version",
                "companion_sensor_count",
                "companion_last_heartbeat",
                "companion_heartbeat",
                "agent_elevated",
                "os_version",
                "boot_time",
            ),
        ),
    ]

    groups = (
        (
            "Storage measurements",
            ("volume_", "disk_"),
        ),
        (
            "Thermal and graphics measurements",
            ("hp_", "acpi_", "nvidia_", "gpu_"),
        ),
        (
            "Battery measurements",
            ("battery_",),
        ),
        (
            "Network measurements",
            ("net_",),
        ),
    )

    for title, prefixes in groups:
        keys = sorted(
            key for key in mapping
            if key.startswith(prefixes)
        )

        cards.append(
            entity_card(title, mapping, keys[:100])
        )

    cards.append(
        markdown(
            "Historical graphs depend on Home Assistant "
            "Recorder settings. Optional agent history "
            "must be enabled separately.\n\n"
            "[Endpoint Intelligence documentation]"
            "(https://github.com/ChristophKomenda/"
            "windows2mqtt/blob/main/docs/"
            "endpoint-intelligence.md)"
        )
    )

    return [card for card in cards if card is not None]


def build_dashboard(devices, registry):
    """Build read-only dashboard configuration for loaded devices."""
    views = []
    overview = [
        markdown(
            "## Windows Endpoint Intelligence\n\n"
            "Choose a Windows device to explore current "
            "observations, diagnostic evidence and "
            "suggested next steps."
        )
    ]

    identities = Counter(
        device["identity"]
        for device in devices
    )

    for device in sorted(
        devices,
        key=lambda item: (
            item["title"].casefold(),
            item["entry_id"],
        ),
    ):
        identity = device["identity"]

        if identities[identity] != 1:
            continue

        if not DEVICE_ID.fullmatch(identity):
            continue

        mapping = resolve_entities(device, registry)

        card = entity_card(
            device["title"],
            mapping,
            (
                "intelligence_health",
                "intelligence_adaptive_assessment",
                "companion_heartbeat",
                "companion_last_heartbeat",
            ),
        )

        if card is not None:
            overview.append(card)

        views.append({
            "title": device["title"],
            "path": "endpoint-" + device["entry_id"],
            "icon": "mdi:microsoft-windows",
            "cards": device_cards(mapping),
        })

    if not views:
        overview.append(
            markdown(
                "No eligible Windows2MQTT companion "
                "devices are currently loaded."
            )
        )

    return {
        "title": "Windows Endpoint Intelligence",
        "views": [{
            "title": "Overview",
            "path": "overview",
            "icon": "mdi:monitor-dashboard",
            "cards": overview,
        }] + views,
    }
