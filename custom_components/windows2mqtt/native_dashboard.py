"""Read-only native dashboard configuration endpoint."""

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, CONF_DEVICE_ID
from .dashboard import build_dashboard


@websocket_api.websocket_command({
    "type": DOMAIN + "/dashboard",
})
@websocket_api.require_admin
@websocket_api.async_response
async def async_dashboard(hass, connection, msg):
    """Build a dashboard for loaded companion config entries."""

    device_registry = dr.async_get(hass)
    entity_registry = er.async_get(hass)

    devices = []

    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is not ConfigEntryState.LOADED:
            continue

        identity = entry.data.get(CONF_DEVICE_ID)

        if not isinstance(identity, str):
            continue

        native = device_registry.async_get_device(
            identifiers={(DOMAIN, identity)}
        )

        mqtt_device = device_registry.async_get_device(
            identifiers={
                ("mqtt", "windows2mqtt_" + identity)
            }
        )

        devices.append({
            "identity": identity,
            "entry_id": entry.entry_id,
            "title": entry.title,
            "native_device_id": (
                native.id if native else None
            ),
            "mqtt_device_id": (
                mqtt_device.id if mqtt_device else None
            ),
        })

    eligible_ids = {
        device[key]
        for device in devices
        for key in (
            "native_device_id",
            "mqtt_device_id",
        )
        if device[key] is not None
    }

    registry = []

    for entity in entity_registry.entities.values():
        if entity.device_id not in eligible_ids:
            continue

        registry.append({
            "entity_id": entity.entity_id,
            "unique_id": entity.unique_id,
            "platform": entity.platform,
            "device_id": entity.device_id,
            "config_entry_id": entity.config_entry_id,
            "disabled": entity.disabled_by is not None,
            "hidden": entity.hidden_by is not None,
        })

    connection.send_result(
        msg["id"],
        build_dashboard(devices, registry),
    )


def async_register(hass):
    """Register the read-only dashboard command."""
    websocket_api.async_register_command(
        hass, async_dashboard
    )
