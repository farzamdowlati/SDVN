# Training-budget and forecast sweep — 250 vehicles / μ=45

**Date:** 2026-12-29  
**Purpose:** Opus-ordered training-budget sweep; determine whether longer training closes the gap to the B1 budget-2 Pareto baseline and whether B5's forecaster beats persistence.

## Setup

- 250 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5, 200 ticks.
- Train seeds 0, 1, 2; eval seeds 100, 101, 102.
- Budgets: 10, 50, 100 episodes; checkpoints evaluated on the same eval seeds.
- Agents: B4 DQN, B5 LSTM→DQN, R1 recurrent DQN.
- Baseline reference from the tuned sweep: B1 greedy budget-2 = Jain 0.960 with 2 migrations.
- Raw results: `02-methodology/sim/training-budget-sweep-250v-results.json`.
- Runner: `02-methodology/agents/training_budget_sweep.py`.

## Results

| Policy | Episodes | Jain (mean ± 95% CI) | Migrations | Overload ticks |
|---|---:|---:|---:|---:|
| B4 DQN | 10 | 0.721 ± 0.055 | 41.4 | 367.9 |
| B4 DQN | 50 | 0.777 ± 0.091 | 39.4 | 407.9 |
| B4 DQN | 100 | 0.790 ± 0.090 | 22.1 | 411.0 |
| B5 LSTM→DQN | 10 | 0.853 ± 0.061 | 57.4 | 437.8 |
| B5 LSTM→DQN | 50 | 0.742 ± 0.081 | 42.1 | 388.1 |
| B5 LSTM→DQN | 100 | 0.731 ± 0.145 | 18.9 | 405.9 |
| R1 recurrent DQN | 10 | 0.555 ± 0.209 | 17.3 | 321.6 |
| R1 recurrent DQN | 50 | 0.597 ± 0.050 | 12.9 | 328.6 |
| R1 recurrent DQN | 100 | 0.560 ± 0.213 | 2.9 | 309.2 |

B5 forecast skill at 100 episodes (MSE vs persistence, 3 seeds):

| Train seed | LSTM MSE | Persistence MSE | Ratio | Beats persistence? |
|---:|---:|---:|---:|---|
| 0 | 0.05982 | 0.05569 | 1.074 | No |
| 1 | 0.05571 | 0.05569 | 1.000 | No |
| 2 | 0.04963 | 0.05569 | 0.891 | Yes |

## Interpretation

- Longer training does not close the gap: B4 improves from 0.721 to 0.790 Jain, but stays far below the B1 budget-2 baseline at 0.960.
- B5 does not improve with more training; its 100-episode mean is lower than its 10-episode mean, and forecast skill is inconsistent (1 of 3 seeds beats persistence at 100 episodes).
- R1 recurrence does not help and has high seed variance.
- The current learned-policy claim is not supported at this regime. The LSTM forecaster is not reliably better than persistence, so the B5 architecture should be treated as a negative/ablation result unless later real-map traces contain learnable temporal structure.
- Next useful test is not more blind episodes; it is the synthetic realism ablations (moving hotspots, platoon-correlated handovers, time/phase observation features) to see whether the learned policy has any exploitable signal at all.

## Decision

- Keep B4 as the main learned comparator; it is the only agent showing a modest training trend.
- Keep B5 and R1 as ablations/negative results; do not make them the headline.
- Move to synthetic realism ablations before any real-map run, per Opus-5.5.
