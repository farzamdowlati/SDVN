# Tuned-baseline Pareto sweep — 250 vehicles / μ=45

**Date:** 2026-12-28  
**Purpose:** execute the advisor/Opus-ordered tuned baseline sweep (threshold × hysteresis × migration budget) and determine whether learned policies are dominated.

## Setup

- 250 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5, 200 ticks.
- Eval seeds 100, 101, 102.
- Baselines: B0–B3; B1 greedy with migration budgets 1,2,4,8,16,32,64; B2 threshold grid over threshold_mult {0.5,0.75,1.0,1.25,1.5} × headroom {0.25,0.5,0.75} × hysteresis {0,0.25,0.5}.
- Raw results: `02-methodology/sim/tuned-baseline-sweep-250v-results.json`.
- Runner: `02-methodology/sim/tuned_baseline_sweep.py`.

## Key results

| Policy | Jain | Overload ticks | Migrations | Cost |
|---|---:|---:|---:|---:|
| B0 static | 0.343 | 198.3 | 0.0 | 0.0 |
| B1 greedy | 0.956 | 502.0 | 60.3 | 274.9 |
| B1 greedy budget 2 | **0.960** | 527.3 | **2.0** | **10.5** |
| B2 threshold | 0.945 | 511.0 | 8.3 | 38.4 |
| B2 tuned 0.75/0.75/0 | 0.947 | 517.7 | 14.0 | 66.4 |
| B3 random | 0.802 | 387.3 | 67.0 | 303.4 |

The learned policies from the corrected 250v run are dominated: B4 Jain 0.756, B5 0.829, R1 0.629.

## Interpretation

- **B1 with a 2-migration budget is the strongest baseline so far**: Jain 0.960 with 2 migrations and cost 10.5. It beats the learned policies and the tuned threshold family on the balance-vs-migrations Pareto criterion.
- B2 tuned does not close the gap: the best B2 family point is Jain 0.947 at 14 migrations.
- The result confirms Opus's warning: an untuned B1/B2 comparison was misleading. A trivial budgeted greedy baseline dominates the current learned policies at the utilization-valid regime.
- The thesis cannot claim a learned-policy advantage at this regime; the next question is whether a learned policy can beat this 2-migration budget frontier under training-budget and synthetic-realism ablations.

## Consequences for WBS

- Step 1 of the Opus order (tuned baseline sweep/Pareto frontier) is complete.
- Step 2 next: training-budget and forecast sweep (100–500+ episodes, learning curves, forecast MAE vs persistence) before judging B4/B5.
- Step 3: moving hotspots, platoon-correlated handovers, time/phase observation features.
- Do not move to the real map yet.
