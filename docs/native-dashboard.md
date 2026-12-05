# Windows Endpoint Intelligence Dashboard

See. Understand. Act.

An optional native Home Assistant dashboard strategy
for Windows2MQTT companion devices.

## Requirements

- Windows2MQTT native companion installed and configured.
- Home Assistant with MQTT integration.
- Administrator access.
- Endpoint Intelligence enabled on the Windows agent
  for the additional diagnostic observations.

The existing MQTT telemetry continues to work without
the companion or dashboard.

## Installation

Enable advanced mode in the Home Assistant user profile.

Under Settings > Dashboards > Resources, add:

```text
/windows2mqtt/strategy.js
```

Select JavaScript Module as the resource type.

Create a new, separate dashboard. Open its raw
configuration editor and use:

```yaml
strategy:
  type: custom:windows2mqtt-intelligence
```

Do not replace an existing dashboard unless you have
backed up its configuration.

The integration does not automatically create or modify
stored dashboards.

## Dashboard experience

### See

Observe endpoint health, current utilization and agent
heartbeat freshness.

### Understand

Explore diagnostic evidence, adaptive observations,
historical data and individual hardware readings.

### Act

Review suggested manual follow-up actions.
The dashboard does not execute operating-system commands
or perform autonomous remediation.

## Device isolation

Dashboard generation uses loaded companion config entries,
exact MQTT identifiers and the Home Assistant device registry.

Native companion entities additionally require matching
config entry ownership.

Hidden, disabled and ambiguous entity records are excluded.

The dashboard endpoint requires administrator access.

## History

History graphs use Home Assistant Recorder data.
They do not directly read the Windows SQLite database.

The optional local Windows history feature is configured
separately.

## Validation boundaries

Python dashboard construction and JavaScript strategy
regression tests cover registry matching, device isolation,
missing observations and error fallbacks.

Actual Home Assistant WebSocket execution, resource loading,
browser rendering, multi-device runtime and non-admin
authorization testing remain pending for this revision.
