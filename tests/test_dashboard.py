import importlib.util
import json
from pathlib import Path

import pytest


path = (
    Path(__file__).resolve().parents[1]
    / "custom_components/windows2mqtt/dashboard.py"
)

spec = importlib.util.spec_from_file_location(
    "endpoint_dashboard",
    path,
)

dashboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dashboard)


def device(identity="endpoint-a", entry="entry-a"):
    return {
        "identity": identity,
        "entry_id": entry,
        "title": identity,
        "native_device_id": "native-" + entry,
        "mqtt_device_id": "mqtt-" + entry,
    }


def row(
    key,
    *,
    identity="endpoint-a",
    entry="entry-a",
    native=False,
    domain="sensor",
    **changes,
):
    value = {
        "entity_id": f"{domain}.{entry.replace('-', '_')}_{key}",
        "unique_id": (
            f"{identity}_companion_{key}"
            if native
            else f"windows2mqtt_{identity}_{key}"
        ),
        "platform": (
            "windows2mqtt" if native else "mqtt"
        ),
        "device_id": (
            ("native-" if native else "mqtt-")
            + entry
        ),
        "config_entry_id": entry if native else "mqtt",
        "hidden": False,
        "disabled": False,
    }

    value.update(changes)

    return value


def test_empty_dashboard():
    result = dashboard.build_dashboard([], [])

    assert len(result["views"]) == 1

    assert "No eligible" in json.dumps(result)


def test_device_view():
    result = dashboard.build_dashboard(
        [device()],
        [row("cpu_usage")],
    )

    assert len(result["views"]) == 2

    assert result["views"][1]["path"] == (
        "endpoint-entry-a"
    )


def test_renamed_entity_resolved():
    entry = row(
        "cpu_usage",
        entity_id="sensor.user_defined_cpu",
    )

    result = dashboard.resolve_entities(
        device(), [entry]
    )

    assert result["cpu_usage"] == (
        "sensor.user_defined_cpu"
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"hidden": True},
        {"disabled": True},
        {"platform": "other"},
        {"device_id": "unrelated"},
        {"unique_id": "unrelated"},
        {"entity_id": "invalid"},
    ],
)
def test_ineligible_entity_ignored(changes):
    assert not dashboard.resolve_entities(
        device(),
        [row("cpu_usage", **changes)],
    )


def test_native_config_entry_isolation():
    assert not dashboard.resolve_entities(
        device(),
        [
            row(
                "agent_version",
                native=True,
                config_entry_id="other",
            )
        ],
    )


def test_native_device_isolation():
    assert not dashboard.resolve_entities(
        device(),
        [
            row(
                "agent_version",
                native=True,
                device_id="other",
            )
        ],
    )


def test_native_domain_validation():
    assert not dashboard.resolve_entities(
        device(),
        [
            row(
                "heartbeat",
                native=True,
                domain="sensor",
            )
        ],
    )


def test_native_heartbeat():
    result = dashboard.resolve_entities(
        device(),
        [
            row(
                "heartbeat",
                native=True,
                domain="binary_sensor",
            )
        ],
    )

    assert "companion_heartbeat" in result


def test_multiple_devices_do_not_share_entities():
    first = device()
    second = device("endpoint-b", "entry-b")

    registry = [
        row("cpu_usage"),
        row(
            "cpu_usage",
            identity="endpoint-b",
            entry="entry-b",
        ),
    ]

    one = dashboard.resolve_entities(
        first, registry
    )

    two = dashboard.resolve_entities(
        second, registry
    )

    assert one
    assert two

    assert not (
        set(one.values()) & set(two.values())
    )


def test_prefix_collision_isolated_by_device():
    first = device()

    other = row(
        "cpu_usage",
        identity="endpoint-a_extra",
        entry="entry-b",
    )

    assert not dashboard.resolve_entities(
        first, [other]
    )


def test_duplicate_registry_identifier_is_excluded():
    one = row("cpu_usage")

    two = row(
        "cpu_usage",
        entity_id="sensor.duplicate_cpu",
    )

    assert not dashboard.resolve_entities(
        device(), [one, two]
    )


def test_duplicate_config_identity_is_excluded():
    result = dashboard.build_dashboard(
        [
            device(),
            device("endpoint-a", "entry-b"),
        ],
        [],
    )

    assert len(result["views"]) == 1


def test_missing_device_registry_does_not_match():
    value = device()
    value["mqtt_device_id"] = None

    assert not dashboard.resolve_entities(
        value, [row("cpu_usage")]
    )


def test_all_intelligence_entities_resolve():
    keys = (
        dashboard.FOUNDATION
        + dashboard.ADAPTIVE
        + dashboard.HISTORY
    )

    registry = [
        row("intelligence_" + key)
        for key in keys
    ]

    result = dashboard.resolve_entities(
        device(), registry
    )

    assert len(keys) == 26
    assert len(result) == 26


def test_all_intelligence_entities_referenced():
    keys = (
        dashboard.FOUNDATION
        + dashboard.ADAPTIVE
        + dashboard.HISTORY
    )

    registry = [
        row("intelligence_" + key)
        for key in keys
    ]

    result = dashboard.build_dashboard(
        [device()], registry
    )

    serialized = json.dumps(result)

    for item in registry:
        assert item["entity_id"] in serialized


def test_history_card_uses_existing_entities_only():
    result = dashboard.history_card(
        "History",
        {"cpu_usage": "sensor.cpu"},
        ["cpu_usage", "missing"],
    )

    assert result["entities"] == ["sensor.cpu"]


def test_missing_history_card():
    assert dashboard.history_card(
        "History", {}, ["missing"]
    ) is None


def test_dashboard_has_no_command_cards():
    result = dashboard.build_dashboard(
        [device()], [row("cpu_usage")]
    )

    permitted = {
        "markdown", "entities", "history-graph"
    }

    for view in result["views"]:
        for card in view["cards"]:
            assert card["type"] in permitted
            assert "tap_action" not in card
            assert "service" not in card


def test_empty_entity_card():
    assert dashboard.entity_card(
        "Missing", {}, ["unknown"]
    ) is None


def test_device_titles_are_not_markdown_templates():
    value = device()
    value["title"] = "{{ states('sensor.secret') }}"

    result = dashboard.build_dashboard(
        [value], [row("intelligence_health")]
    )

    for view in result["views"]:
        for card in view["cards"]:
            if card["type"] == "markdown":
                assert "sensor.secret" not in card["content"]
