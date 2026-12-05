# Windows Endpoint Intelligence

Stay aware. Stay prepared. Stay ahead.

Endpoint Intelligence interprets existing Windows hardware
observations and provides advisory diagnostic assessments.

## Enable the experimental feature

Add the following option to an existing agent configuration:

```json
"endpoint_intelligence": true
```

Keep the existing device ID and provider configuration.

The feature is disabled by default and introduces no
additional mandatory runtime dependencies.

## Intelligence entities

| Entity | Purpose |
| --- | --- |
| Endpoint health assessment | Advisory overall observation |
| Endpoint diagnostic evidence | Observed conditions |
| Recommended endpoint action | Suggested manual follow-up |
| Resource assessment | Instantaneous CPU and memory utilization |
| Storage capacity assessment | Observed volume utilization |
| Physical disk health assessment | Reported disk status |
| Observed thermal assessment | Selected temperature observations |
| Battery assessment | Charge level and power source |
| Battery capacity assessment | Matched full/design capacity comparison |
| Observed network assessment | Observed interface link states |
| Observation quality | Scope of available observations |

## Assessment boundaries

- CPU and memory: high instantaneous utilization at 95%.
- Storage: capacity attention at 85%, low capacity at 95%.
- Selected temperature observations: attention at 90 C.
- Battery charge: low charge on DC power at 15% or less.
- Battery capacity: reduced reported capacity below 70%.

These are advisory heuristics, not vendor-certified
hardware safety thresholds.

Missing measurements remain unknown.
Optional or unsupported providers do not imply failure.

Network link state does not establish internet availability.
Reported disk health does not predict future failure.
A single high CPU reading does not establish sustained load.
Battery capacity measurements may vary by firmware.

No autonomous remediation or control is performed.

Existing MQTT discovery identities remain unchanged.
Third-party provider identifiers are never overwritten.

Disabling Intelligence stops publishing its new sensors.
Previously retained discovery entries may require manual
cleanup using the existing documented MQTT cleanup process.

Native Windows runtime validation remains pending for this
development revision.
