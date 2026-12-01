# Windows2MQTT Companion

Native Home Assistant diagnostics for the existing Windows agent.

## Requirements

- Home Assistant 2026.6 or newer
- Configured Home Assistant MQTT integration
- Windows2MQTT agent 0.3.0 or newer
- Agent and Home Assistant connected to the same MQTT broker
- Broker ACL permitting the companion heartbeat topic

## Installation

The companion is currently an experimental custom integration.

1. Add this GitHub repository as a custom integration repository
   in HACS or the supported Home Assistant Marketplace.
2. Install Windows2MQTT and restart Home Assistant.
3. Start or upgrade the external Windows2MQTT agent.
4. Open Settings > Devices & services.
5. Confirm the discovered Windows2MQTT integration.

Alternatively, add Windows2MQTT manually and enter the
device_id from config.local.json.

Never share the full configuration file because it may
contain MQTT credentials.

## Existing MQTT devices

All original hardware entities remain managed by MQTT Discovery.
The companion adds a separate diagnostic device to avoid
changing existing entity IDs or device ownership.

## Additional diagnostics

- Agent version
- Published sensor count
- Last received heartbeat
- Heartbeat freshness

One configuration entry is supported per unique agent ID.

## MQTT protocol

Topic:

    windows2mqtt/DEVICE_ID/companion/heartbeat

QoS 1, not retained.

Example:

    {
      "protocol": 1,
      "device_id": "example-device",
      "agent_version": "0.3.0",
      "sensor_count": 57,
      "interval": 60
    }

Heartbeat publication occurs after a successful telemetry cycle.

Freshness expires after max(180, interval * 4 + 120) seconds,
or when the agent reports offline.

No commands, passwords, tokens or hardware identifiers
are included in the companion payload.

## Upgrade notes

Existing MQTT topics, device IDs and configurations are preserved.

If the broker has a strict topic allowlist, permit the agent
to publish its new heartbeat topic and Home Assistant to
subscribe to it.

Older agents continue to publish their existing MQTT entities
but do not provide companion heartbeat diagnostics.

## Validation

Protocol tests and static integration validation are provided.
Live Home Assistant setup, reload, unload, discovery and
multi-device tests are required before a stable release.
