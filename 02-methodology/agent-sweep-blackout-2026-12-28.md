# Migration-blackout sweep — 100 vehicles

**Date:** 2026-12-28  
**Purpose:** test the mobility-cost mechanism: if migration causes temporary service degradation, does the low-migration learned policy beat greedy?

## Setup

- 100 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5.0, 200 ticks.
- Training seeds 0–9; evaluation seeds 0, 1, 2; 10 episodes.
- Migration blackout: 5 ticks, target service multiplier 0.5.
- Baseline no-blackout sweep: `02-methodology/sim/agent-sweep-mobility-100v-results.json`.
- Raw blackout results: `02-methodology/sim/agent-sweep-blackout5-100v-results.json`.

## Aggregate (mean over evaluation rows)

| Policy | Jain | p95 | Migrations | Cost | Blackout ticks | Storm imbalance |
|---|---:|---:|---:|---:|---:|---:|
| B1 greedy | 0.700 | 2.00 | 59.7 | 253.1 | 201.3 | 0.370 |
| B2 threshold | 0.840 | 2.00 | 0.7 | 3.1 | 3.3 | 0.220 |
| B4 DQN | 0.810 | 2.47 | 1.5 | 6.6 | 5.5 | 0.240 |
| B5 LSTM→DQN | 0.790 | 2.60 | 1.9 | 8.3 | 6.6 | 0.260 |
| R1 recurrent DQN | 0.810 | 2.47 | 1.1 | 5.0 | 3.6 | 0.240 |

## Interpretation

- The blackout mechanism reverses the raw-Jain ordering: B1 falls to Jain `0.700` while B4/R1 reach `0.810` and B5 `0.790`.
- B1 pays for its aggressive migration policy with `201` blackout controller-ticks; B4/R1 pay `3.6–5.5`.
- B1 still has lower p95 (`2.00` vs `2.47–2.60`), so the claim must be multi-objective: learned policies achieve much better fairness and lower migration/blackout cost, not lower latency on every metric.
- This is the strongest current thesis result: mobility-aware cost-aware balancing matters when migration has a service-disruption cost.

**Limitation:** the blackout duration/multiplier is an optional model parameter, not yet validated against Mininet-WiFi/Ryu or published measurements. Treat this as a sensitivity result and a Tier-2 validation target.
