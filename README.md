# Windows2MQTT

Read-only Windows hardware telemetry for Home Assistant via MQTT Discovery. No additional kernel driver is installed by this project. Windows and vendor drivers already present on the host may provide data.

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

CI tests mocked providers and discovery on Windows and Linux. Real hardware and MQTT integration tests must be performed on the target Windows system. Initial project version 0.1.0; no package is published yet.
