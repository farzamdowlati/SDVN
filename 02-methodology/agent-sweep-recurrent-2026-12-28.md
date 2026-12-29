# Recurrent-policy ablation — 100 vehicles

**Date:** 2026-12-28  
**Purpose:** test whether recurrence in the policy (DRQN-style) helps beyond B4 stacked windows and B5 forecast→DQN.

## Setup

- 100 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5.0, 200 ticks.
- Training seeds 0–9; evaluation seeds 0, 1, 2; 10 training episodes.
- Runner: `02-methodology/agents/run_sweep.py --include-recurrent`.
- Raw results: `02-methodology/sim/agent-sweep-recurrent-100v-results.json`.

## Aggregate result (mean ± std over 30 evaluation rows)

| Policy | Jain | p95 response | Migrations |
|---|---:|---:|---:|
| B1 greedy | 0.992 ± 0.007 | 1.00 ± 0.00 | 58.7 ± 4.5 |
| B2 threshold | 0.840 ± 0.012 | 2.00 ± 0.00 | 0.7 ± 0.6 |
| B4 DQN | 0.969 ± 0.031 | 1.00 ± 0.00 | 5.1 ± 3.4 |
| B5 LSTM→DQN | 0.947 ± 0.077 | 1.20 ± 0.66 | 4.6 ± 3.7 |
| R1 recurrent DQN | 0.960 ± 0.039 | 1.03 ± 0.18 | 5.7 ± 3.3 |

## Interpretation

- Recurrent policy does not beat the stacked-window B4 baseline.
- It is close to B4 and better than B5 on p95/variance, but it does not justify claiming a recurrence benefit by itself.
- B4 remains the best learned policy in this scenario; B1 remains the raw-Jain leader at much higher migration cost.
- The next WBS item is the remaining mobility metric contract (`2.6`), then the migration-blackout matrix (`5.1/5.2`).
