# Endpoint Intelligence — release validation

## Quality engineering

The candidate introduces defensive handling for:

- MQTT connection changes and observation discontinuities.
- Companion reporting interval boundaries.
- Invalid numeric MQTT states.
- Unexpected SQLite file types.
- Windows file reparse attributes.
- Hard-linked database files.
- Invalid historical baseline values.
- Reserved dashboard diagnostic identifiers.

## Validation scope

Local regression suites and Windows/Ubuntu CI provide
automated validation of the measured source code.

Coverage measurements distinguish the Windows agent
package from the Home Assistant companion package.

Coverage is not proof of correct physical hardware
behavior or a vulnerability-free implementation.

## Runtime validation still required

- Physical Windows agent and scheduled-task upgrade.
- Sleep, wake, reboot and power-source transitions.
- MQTT reconnect and publication acknowledgement failures.
- Numeric unknown-state handling in actual Home Assistant.
- Home Assistant configuration entry setup and unload.
- Real device registry matching and multi-device isolation.
- WebSocket authorization and browser rendering.
- Historical database ACL and reparse-point behavior.
- Long-running observation and retention behavior.

Filesystem checks do not establish protection against
concurrent changes by an untrusted process with write
access to the installation directory.

Keep local configuration and history files in a
trusted, access-controlled Windows directory.

No production deployment has been performed by this
quality revision.
