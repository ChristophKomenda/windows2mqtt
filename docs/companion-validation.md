# Companion runtime validation

## December 1, 2026

Environment:

- HP ZBook Power G9
- Windows2MQTT agent 0.3.0
- Raspberry Pi 5
- Home Assistant Container
- Local Mosquitto MQTT broker

Confirmed:

- Windows agent upgrade successful.
- 29 agent and protocol regression tests passed.
- Existing configuration preserved.
- Scheduled task running.
- Companion integration loaded successfully.
- Configuration entry and four diagnostic entities created.
- German translations rendered correctly.
- Live MQTT heartbeat received.
- Agent version 0.3.0 and 57 readings reported.

Issue identified:

MQTT callbacks were executed in a worker thread.
Calling async_dispatcher_send from that thread triggered
Home Assistant's thread-safety protection.

Companion 0.1.1 marks MQTT handlers and timer callbacks
as event-loop-safe Home Assistant callbacks.

Post-fix runtime validation is pending.
