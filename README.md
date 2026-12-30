# Windows2MQTT — Windows Endpoint Intelligence for Home Assistant


**Stable Home Assistant integration:** [Latest published release](https://github.com/ChristophKomenda/windows2mqtt/releases/latest). Development milestone notes below describe their respective historical versions.



**Stay aware. Stay prepared. Stay ahead.**

Understand your Windows PC, recognize unusual observations
and make informed decisions through Home Assistant.

Local-first, read-only Windows hardware monitoring,
adaptive diagnostics and optional historical intelligence.

[![Open in HACS / Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ChristophKomenda&repository=windows2mqtt&category=integration)

**Windows2MQTT** is included in the [HACS default catalog](https://github.com/hacs/default/pull/15900). HACS installs the optional Home Assistant companion; the Windows agent and MQTT must be configured separately.

[Install the Windows agent](#install-on-windows) · [Set up the companion](docs/home-assistant-companion.md)

[![Release](https://img.shields.io/github/v/release/ChristophKomenda/windows2mqtt?include_prereleases&label=release)](https://github.com/ChristophKomenda/windows2mqtt/releases)
[![CI](https://github.com/ChristophKomenda/windows2mqtt/actions/workflows/ci.yml/badge.svg)](https://github.com/ChristophKomenda/windows2mqtt/actions/workflows/ci.yml)
[![Native dashboard](https://github.com/ChristophKomenda/windows2mqtt/actions/workflows/dashboard.yml/badge.svg)](https://github.com/ChristophKomenda/windows2mqtt/actions/workflows/dashboard.yml)
[![HACS & Hassfest](https://github.com/ChristophKomenda/windows2mqtt/actions/workflows/home-assistant.yml/badge.svg?branch=main)](https://github.com/ChristophKomenda/windows2mqtt/actions/workflows/home-assistant.yml)

No additional kernel driver is installed by this project.
Existing Windows and vendor drivers may provide data.

## One product. Two complementary components.

| Component | Purpose |
| --- | --- |
| Windows telemetry agent | Collect hardware observations and publish MQTT entities |
| Native Home Assistant companion | Add heartbeat diagnostics and an optional native dashboard |

The Windows agent runs on the monitored Windows host.
The companion is installed separately in Home Assistant.

## See. Understand. Act.

| User need | Product response |
| --- | --- |
| Understand current system health | Hardware observations and diagnostic assessments |
| Recognize sustained resource pressure | Adaptive observation windows |
| Understand unusual temperatures | Same-sensor baseline comparisons |
| Review storage and battery behavior | Capacity assessments and historical observations |
| Understand monitoring reliability | Heartbeat freshness and collection-duration baselines |
| Choose a meaningful next step | Diagnostic evidence and advisory recommendations |

## Previous beta milestone — v0.4.0-beta.1

- 9 modular hardware and system providers.
- 26 additional optional Intelligence entities.
- 4 native companion diagnostic entities.
- Optional bounded SQLite observation history.
- Native Home Assistant dashboard strategy.
- Existing MQTT discovery identities preserved.
- No additional mandatory runtime dependencies.
- No remote operating-system control.

This beta extends the previously physically validated
Windows2MQTT agent. The new Intelligence features require
additional physical Windows and Home Assistant runtime
validation.

[Explore Endpoint Intelligence](docs/endpoint-intelligence.md) ·
[Native dashboard setup](docs/native-dashboard.md) ·
[Validation boundaries](docs/release-validation.md)

[View historical beta release](https://github.com/ChristophKomenda/windows2mqtt/releases/tag/v0.4.0-beta.1)

<!-- ux-guided-entry -->
## Choose your next step

Monitor a Windows PC or laptop in Home Assistant without installing an additional kernel driver.

- **New installation:** [Install on Windows](#install-on-windows).
- **Hardware support:** [Providers](#providers).
- **Existing agent:** [Home Assistant companion](#home-assistant-companion-integration).
- **Understand endpoint health:** [Endpoint Intelligence](#windows-endpoint-intelligence).
- **Explore diagnostics visually:** [Native dashboard](docs/native-dashboard.md).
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

Existing companion heartbeat diagnostics were physically
validated with agent 0.3.0. The new Intelligence
dashboard requires the 0.4.0 beta agent for its additional metrics.

**Available in the HACS default catalog.**

Search for **Windows2MQTT** in HACS to install the
native Home Assistant companion integration.
Companion runtime was validated with synthetic MQTT fixtures
in an isolated Home Assistant environment. Additional physical
dashboard validation remains required.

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

CI tests mocked providers and discovery on Windows and Linux. Real hardware and MQTT integration tests must be performed on the target Windows system. Historical version 0.2.0 validation: Windows hardware probe and MQTT publication of 61 readings were validated on an HP ZBook Power G9 before final hardening. Final hardening and scheduled-task validation are pending.

## 0.2.0 upgrade
Keep your existing config.local.json and device_id. Existing sensor keys and discovery topics remain unchanged. The new AC power binary sensor is additive. `Last boot` provides a timestamp while the original numeric uptime remains intact. The exact legacy six-provider default is migrated at runtime to include `diagnostics`, `network`, `graphics`; custom selections are preserved. Set `provider_config_version: 2` to explicitly retain any selection, including the legacy six. No credentials or IDs are rewritten by the agent. Virtual/loopback interfaces matching common names are omitted by default; set `include_virtual_network: true` to include them. Previously discovered filtered sensors may require manual removal. Binary sensors use shared availability rather than unsupported expiry metadata. Generic graphics inventory works via CIM; dedicated AMD/Intel telemetry is not implemented. Third-party Python packages can register a callable returning Sensor objects through the `windows2mqtt.providers` entry-point group. Only install trusted plugins. Set `skip_gpu_on_battery: true` to omit NVIDIA polling on battery (existing readings expire). Default is false to preserve behavior.

## Scheduled deployment
Run `register-task.ps1` in your Windows session after installing and testing. Default is standard user at logon; `-Elevated` requests highest privileges and requires an administrator PowerShell. Uses the current user, not SYSTEM; this is a scheduled task, not a native Windows service. Stop the foreground agent first. Remove via `Unregister-ScheduledTask -TaskName Windows2MQTT -Confirm:$false`. Keep installation and credentials protected. The project is read-only telemetry; no command/control topics.


## Historical validation — Version 0.2.1 — Silent Background Operation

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

## Upgrade to Endpoint Intelligence

Keep your existing `config.local.json`, device ID,
provider selection and scheduled-task configuration.

The new Intelligence features are opt-in.

Add these options to your existing configuration:

```json
{
  "endpoint_intelligence": true,
  "endpoint_history": false
}
```

Enable persistent history separately by setting
`endpoint_history` to `true`.

Do not replace your existing configuration with this
example. Back up your configuration and test the beta
before using it in a production installation.

Existing telemetry remains supported without enabling
the Intelligence features.

## Community ecosystem

Windows2MQTT is part of an independent local-first
monitoring ecosystem.

- [Home Assistant Community Apps](https://github.com/ChristophKomenda/home-assistant-apps)
- [Infrastructure NOC](https://github.com/ChristophKomenda/infrastructure-noc)
- [Infrastructure HA Monitor](https://github.com/ChristophKomenda/infrastructure-ha-monitor)
- [Powerline2MQTT](https://github.com/ChristophKomenda/powerline2mqtt)
- [Pironman 5 Integration](https://github.com/ChristophKomenda/pironman5-homeassistant-container)

Windows2MQTT remains an external Windows agent with an
optional native Home Assistant integration. It is not
distributed as a Supervisor app.

Direct compatibility with other monitoring products
must be evaluated independently.

<!-- github-sponsors:begin -->

## Support open-source development

[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/ChristophKomenda)

If you find this project useful, consider supporting its continued development, testing, documentation and maintenance.

[Become a GitHub Sponsor](https://github.com/sponsors/ChristophKomenda)

Sponsorship is voluntary and helps support sustainable,
local-first open-source development.

<!-- github-sponsors:end -->
