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

## Adaptive Intelligence

Eight additional entities describe observed behavior
over time instead of relying exclusively on individual
measurements.

- Sustained resource utilization across consecutive samples.
- CPU median baseline from at least ten prior observations.
- Memory utilization trends.
- Same-sensor thermal deviations.
- Same-volume storage utilization trends.
- Continuous observation duration.
- Baseline quality.
- Advisory adaptive assessment.

The observer retains up to 120 samples in memory.
Baseline comparisons consider observations from the last
hour. Baselines require at least ten minutes of observation.

Observation continuity is reset after significant sampling
gaps, uptime regression, clock discontinuities, detected
power-source transitions and interrupted MQTT publication.

Missing readings are not interpreted as zero.
CPU baselines exclude the current sample.

Thermal deviations describe observations, not vendor
hardware safety limits. Storage growth does not establish
a disk failure or memory leak.

The observer does not perform autonomous remediation.

The existing endpoint_intelligence option enables both
foundation and adaptive diagnostics.

No persistent history is enabled in this phase.
Native Windows runtime validation remains pending.

## Historical Intelligence

Optional local SQLite history provides seven additional
diagnostic entities.

Enable both options in the existing agent configuration:

```json id="4ta8ra"
{
  "endpoint_intelligence": true,
  "endpoint_history": true
}
```

Merge these options into your existing configuration.
Do not replace your existing configuration or device ID.

History is disabled by default.

### Historical metrics

- Observation quality and sample count.
- Share of assessed observations requiring attention.
- Observed health recoveries.
- Hardware collection duration.
- Median baseline from up to 120 prior observations.
- Advisory collection-duration assessment.

### Persistence boundaries

- Seven-day observation retention.
- Maximum 50,000 rows per database.
- Aggregation over the previous 24 hours.
- Separate agent identity and observation session.
- At least 20 prior observations for a collection baseline.
- Current observations excluded from the baseline.
- Database errors do not stop normal telemetry.

Historical health describes the foundation assessment.
It does not include every adaptive diagnostic condition.

Recoveries are inferred from consecutive observations
within the same session and configured observation gap.
They do not prove that a hardware problem was resolved.

Collection duration describes the complete hardware
provider collection cycle, not individual provider latency.

The attention share is sample-based and excludes unknown
observations. It does not represent system downtime.

### Local data and privacy

The database is stored beside the existing local agent
configuration, using the existing agent identity.

It stores timestamps, derived health classifications,
collection durations and recovery indicators.

No credentials, raw provider payloads, process lists,
network addresses or hardware serial numbers are stored.

Keep the installation and database directory protected
by appropriate Windows file permissions.

Disabling history does not delete existing observations.
Stop the agent before manually deleting its database
and associated SQLite sidecar files.

Row retention is bounded; physical SQLite file size may
not immediately decrease after deletion.

Windows ACL and reparse-point hardening, long-duration
runtime validation and production migration testing
remain separate validation gates.

## Native product experience

The optional Home Assistant dashboard organizes endpoint
observations according to See, Understand and Act.

It provides an overview and separate views for loaded
Windows2MQTT companion devices.

[Native dashboard setup](native-dashboard.md)

Existing dashboards and MQTT entities are not modified
automatically.
