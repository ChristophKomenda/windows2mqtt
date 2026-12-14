# Windows2MQTT 0.4.2

## HACS documentation maintenance

- Document successful inclusion in the HACS default catalog.
- Prioritize installation through HACS search.
- Remove outdated pending catalog inclusion notices.
- Preserve custom repository installation as a fallback.
- No runtime functionality or dependency changes.

# Windows2MQTT 0.4.0 Beta 1

## Windows Endpoint Intelligence

- Eleven optional foundation diagnostic entities.
- Eight adaptive observation entities.
- Seven optional historical diagnostic entities.
- Bounded local SQLite observation history.
- Native Home Assistant dashboard strategy.
- Per-device registry-based dashboard resolution.
- Read-only administrator-protected WebSocket endpoint.
- Defensive numeric state handling.
- MQTT observation continuity improvements.
- Additional database file-type validation.
- Existing provider and discovery identities preserved.
- No additional mandatory runtime dependencies.

Endpoint Intelligence and persistent history are disabled
by default.

Physical Windows validation, complete Home Assistant
runtime validation and further software supply-chain
hardening remain pending.

# Unreleased - 0.3.0

- Add a versioned, non-retained companion heartbeat.
- Introduce experimental native Home Assistant integration.
- Preserve existing MQTT discovery topics and device IDs.
- Add companion protocol regression tests and validation.

# Changelog

## 0.2.0
- Device-scoped Windows mutex and MQTT disconnect diagnostics.
- Optional battery-aware NVIDIA polling, generic graphics inventory, network and agent diagnostics.
- Additive binary AC power, boot timestamp and display precision.
- Scheduled task installation and rotating logs.
- Existing entity IDs and config preserved.
- Windows validation pending.

### Final hardening
- Migrate the exact legacy default provider list without changing custom selections.
- Handle mutex access-denied and duplicate instances without a traceback.
- Acquire instance lock before opening rotating logs.
- Scope pytest collection to current tests and omit backup directories.
- Filter common virtual network adapters by default with opt-in.
- Log active providers, permissions and per-provider reading counts.
- Avoid unsupported binary sensor expiry metadata.
