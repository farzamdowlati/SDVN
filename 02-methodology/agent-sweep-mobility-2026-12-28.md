# Mobility-metric sweep — 100 vehicles

**Date:** 2026-12-28  
**Purpose:** measure the new WP2.6 mobility metrics on the deterministic 10-seed 100v scenario.

## Setup

- Scenario: 100 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5.0, 200 ticks.
- Seeds: training 0–9, evaluation 0, 1, 2; 10 episodes.
- Raw results: `02-methodology/sim/agent-sweep-mobility-100v-results.json`.
- Handover storm threshold: ≥10 handovers/tick (observed p95 = 11, max = 13).

## Result (mean over evaluation rows)

| Policy | Jain | p95 | Migrations | Cost | Handover-induced migrations | Storm imbalance |
|---|---:|---:|---:|---:|---:|---:|
| B1 greedy | 0.992 | 1.00 | 58.7 | 248.1 | 58.7 (100%) | 0.034 |
| B2 threshold | 0.840 | 2.00 | 0.7 | 3.1 | 0.7 (67%) | 0.224 |
| B4 DQN | 0.969 | 1.00 | 5.1 | 21.8 | 4.4 (81.5%) | 0.073 |
| B5 LSTM→DQN | 0.947 | 1.20 | 4.6 | 19.5 | 3.9 (74%) | 0.097 |
| R1 recurrent DQN | 0.960 | 1.03 | 5.7 | 24.3 | 5.2 (86.6%) | 0.084 |

Lead-time events are effectively zero for the learned policies (0–0.03 events/run), so there is no evidence of proactive migration before overload yet.

## Interpretation

- B1's fairness relies on frequent migrations, and every B1 migration is handover-induced in this scenario.
- B4 achieves near-B1 fairness/latency with ~11× fewer migrations and lower cost, but B1 has lower storm imbalance.
- The mobility claim must be stated carefully: the learned policy is more stable and cheaper, not better on every storm metric.
- Lead time is currently not demonstrated; do not claim proactivity from this sweep.
- Next: migration-blackout matrix and a trace-backed SUMO scenario; B6 still required.
