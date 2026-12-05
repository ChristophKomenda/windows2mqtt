# Windows2MQTT — Windows PC Hardware Monitoring for Home Assistant

Read-only Windows hardware telemetry for Home Assistant via MQTT Discovery. No additional kernel driver is installed by this project. Windows and vendor drivers already present on the host may provide data.

<!-- ux-guided-entry -->
## Choose your next step

Monitor a Windows PC or laptop in Home Assistant without installing an additional kernel driver.

- **New installation:** [Install on Windows](#install-on-windows).
- **Hardware support:** [Providers](#providers).
- **Existing agent:** [Experimental companion](#home-assistant-companion-integration).
- **Background monitoring:** [Scheduled deployment](#scheduled-deployment).

**First success:** Confirm fresh Windows entities in Home Assistant. Missing optional readings do not necessarily indicate a failure.

## Home Assistant Companion Integration

Native Home Assistant diagnostics complement the existing
Windows hardware sensors without replacing MQTT Discovery.

- Automatic agent discovery
- Guided configuration
- Multiple Windows devices
- Agent version and sensor count
- Heartbeat freshness and last-seen diagnostics
- English and German translations
- Local-only, read-only communication

[![Open Home Assistant](https://my.home-assistant.io/badges/config_integrations.svg)](https://my.home-assistant.io/redirect/config_integrations/)

[Companion installation and configuration](docs/home-assistant-companion.md)

The companion is experimental and requires Windows2MQTT
agent 0.3.0 or newer. Public catalog inclusion and runtime
validation are pending.

Existing Windows installation and MQTT Discovery remain
supported without the companion.

## Windows Endpoint Intelligence

Experimental diagnostic assessments from existing
Windows hardware observations.

- Resource and storage assessments
- Thermal and battery observations
- Network interface diagnostics
- Diagnostic evidence and suggested follow-up
- Explicit unknown and partial observation states

The feature is disabled by default.
No additional hardware polling or runtime dependencies.

[Endpoint Intelligence documentation](docs/endpoint-intelligence.md)

## Native Endpoint Dashboard

**See. Understand. Act.**

An optional Home Assistant dashboard strategy presents
endpoint health, adaptive observations, historical
diagnostics and suggested next steps.

- Overview and separate Windows device views.
- Existing entity and device registry identities.
- Native Home Assistant cards and Recorder graphs.
- Read-only, administrator-protected configuration endpoint.
- No automatic modification of existing dashboards.

[Native dashboard setup](docs/native-dashboard.md)

Experimental: native runtime and browser validation
remain pending.

## Providers

- System: CPU, memory, uptime, volumes, aggregate battery state (psutil)
- HP: optional InstrumentedBIOS numeric sensors and status
- ACPI: optional firmware thermal zones; near-zero values omitted as suspicious
- NVIDIA: optional nvidia-smi, GPU UUID-based identity, unsupported values omitted
- Storage: physical disk health, temperature, wear and power-on hours where exposed
- Battery: optional WMI full/design capacity and cycle count

Unsupported providers are isolated. Dell, Lenovo, AMD and Intel systems can use generic providers; dedicated OEM and AMD/Intel GPU telemetry are not yet implemented. HP firmware readings may be stale or disagree with other sources. Zero RPM is reported as supplied, not verified physical fan speed.

## Install on Windows

Requires Python 3.10+, PowerShell and a reachable MQTT broker. Run PowerShell in the extracted project directory (administrator privileges may be needed for certain firmware or storage readings):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
.\.venv\Scripts\python.exe -m windows2mqtt.agent
```

The installer creates a virtual environment, installs dependencies, runs tests and probes hardware before asking for MQTT settings. No broker settings are changed. Enable the MQTT integration and discovery in Home Assistant. Stop with Ctrl+C. To probe without publishing: `python -m windows2mqtt.agent --probe` (use the venv interpreter).

Configuration is saved in `config.local.json` (ignored by Git). It contains credentials in plaintext; restrict file access to your Windows account and do not share or commit it. Use a dedicated MQTT account restricted to the agent's discovery/state topics and read access to `homeassistant/status`. Port 1883 is unencrypted; use only on a trusted local network, or set `tls: true`, the TLS port and optional `ca_file` for a configured TLS broker. Do not expose MQTT to the internet.

The generated device ID is stable as long as the configuration is retained. Never copy it to another host. Poll interval defaults to 60 seconds, configurable in the file; optional providers may extend cycle time. Discovery and availability are retained, measurement values are not; expiry and last will cover missing readings/disconnections. Removed sensors may leave retained discovery entries: remove the corresponding config topic with an empty retained payload and remove any stale HA entity if needed. No automatic discovery deletion is performed. No remote commands are supported.

## Development

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

CI tests mocked providers and discovery on Windows and Linux. Real hardware and MQTT integration tests must be performed on the target Windows system. Version 0.2.0; Windows hardware probe and MQTT publication of 61 readings were validated on an HP ZBook Power G9 before final hardening. Final hardening and scheduled-task validation are pending.

## 0.2.0 upgrade
Keep your existing config.local.json and device_id. Existing sensor keys and discovery topics remain unchanged. The new AC power binary sensor is additive. `Last boot` provides a timestamp while the original numeric uptime remains intact. The exact legacy six-provider default is migrated at runtime to include `diagnostics`, `network`, `graphics`; custom selections are preserved. Set `provider_config_version: 2` to explicitly retain any selection, including the legacy six. No credentials or IDs are rewritten by the agent. Virtual/loopback interfaces matching common names are omitted by default; set `include_virtual_network: true` to include them. Previously discovered filtered sensors may require manual removal. Binary sensors use shared availability rather than unsupported expiry metadata. Generic graphics inventory works via CIM; dedicated AMD/Intel telemetry is not implemented. Third-party Python packages can register a callable returning Sensor objects through the `windows2mqtt.providers` entry-point group. Only install trusted plugins. Set `skip_gpu_on_battery: true` to omit NVIDIA polling on battery (existing readings expire). Default is false to preserve behavior.

## Scheduled deployment
Run `register-task.ps1` in your Windows session after installing and testing. Default is standard user at logon; `-Elevated` requests highest privileges and requires an administrator PowerShell. Uses the current user, not SYSTEM; this is a scheduled task, not a native Windows service. Stop the foreground agent first. Remove via `Unregister-ScheduledTask -TaskName Windows2MQTT -Confirm:$false`. Keep installation and credentials protected. The project is read-only telemetry; no command/control topics.


## Version 0.2.1 — Silent Background Operation

This maintenance release prevents visible console windows
during scheduled hardware telemetry collection.

- PowerShell and NVIDIA subprocesses use CREATE_NO_WINDOW
  on Windows.
- Existing pythonw.exe scheduled-task deployment is retained.
- Portable fallback for non-Windows unit testing.
- Regression tests cover both subprocess launch paths.
- No changes to provider configuration, device identity,
  MQTT topics or sensor identifiers.

### Live validation

Validated locally on an HP ZBook Power G9:

- Elevated scheduled agent restarted successfully.
- MQTT connection established.
- All nine providers returned readings.
- 57 sensor readings published successfully.

Extended observation of console-window behavior and
fresh-logon validation remain outstanding.

<!-- github-sponsors:begin -->

## Support open-source development

[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/ChristophKomenda)

If you find this project useful, consider supporting its continued development, testing, documentation and maintenance.

[Become a GitHub Sponsor](https://github.com/sponsors/ChristophKomenda)

Sponsorship is voluntary and helps support sustainable,
local-first open-source development.

<!-- github-sponsors:end -->
