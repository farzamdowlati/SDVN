# Tier-1 calibration result — 2026-12-28

**Purpose:** select a controlled operating regime for later agent development. This is calibration evidence, not a thesis result.

## Manifest

`02-methodology/sim/calibration-manifest.json`

Configuration: 3 controllers, 15 RSUs, 300 vehicles, 600 ticks, fixed service rate `mu_override=45`, hotspot multiplier 5.0, overload persistence `tau=2`, telemetry dropout 0.0, seeds 0/1/2.

The fixed service rate and strong hotspot make spatial imbalance visible while preserving migration-cost and re-migration trade-offs. Vehicle handover remains an explicit environmental disturbance and is reported separately.

## Reproduced aggregate output

Raw output: `02-methodology/sim/calibration-results.json`.

| Policy | Jain mean | p95 response time | Packet loss | Overload events | Migrations | Migration cost | Re-migrations |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 static | 0.3823 | 4.00 | 0.3212 | 1.0 | 0.0 | 0.0 | 0.0 |
| B1 greedy | 0.9912 | 4.00 | 0.2526 | 7.7 | 174.3 | 805.5 | 118.7 |
| B2 threshold | 0.9930 | 4.00 | 0.2522 | 4.0 | 3.0 | 15.5 | 0.0 |
| B3 random | 0.9839 | 4.00 | 0.2538 | 11.0 | 194.0 | 893.6 | 141.0 |

## Interpretation and limits

- The regime separates static, greedy, threshold, and random policies on fairness, packet loss, overload events, and migration stability.
- B2 is a strong reactive comparator and must not be treated as a weak strawman.
- The p95 response-time value is still quantized at 4 ticks in this short calibration. The metric is now timestamp-derived, but the queue/service discretization needs a finer-grained or more varied latency scenario before latency can be a sensitive primary outcome.
- The packet-loss and response-time distributions must be inspected per seed and across additional demand/mobility regimes before selecting final thesis scenarios.
- No agent has been trained; no causal or superiority claim is made here.
