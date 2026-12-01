"""Protect event-loop callback declarations."""

import ast
from pathlib import Path


def test_mqtt_callbacks_are_event_loop_safe():
    source = (
        Path(__file__).resolve().parents[1]
        / "custom_components/windows2mqtt/__init__.py"
    )

    tree = ast.parse(source.read_text())

    required = {
        "notify",
        "expire",
        "cancel_timer",
        "receive_heartbeat",
        "receive_availability",
    }

    found = set()

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.FunctionDef)
            and node.name in required
        ):
            assert any(
                isinstance(decorator, ast.Name)
                and decorator.id == "callback"
                for decorator in node.decorator_list
            ), f"{node.name} must run in the event loop"

            found.add(node.name)

    assert found == required
