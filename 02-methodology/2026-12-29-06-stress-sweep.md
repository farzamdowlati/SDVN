# Stress sweep — utilization × blackout duration

**Date:** 2026-12-29  
**Purpose:** execute Opus-5.5's single recommended experiment: does a bounded positive learned-policy region exist under high utilization and blackout?  
**Raw results:** `02-methodology/sim/stress-sweep-250v-results.json`  
**Runner:** `02-methodology/agents/stress_sweep.py`

## Blackout mechanism definition

- Tick = 1 simulated second.
- `migration_blackout_ms` is a **fractional processing pause on the target controller in the migration tick**.
- If the pause fraction is `f = min(1, blackout_ms/1000)`, service capacity is scaled by `1 - f * (1 - 0.5)` (the existing 0.5 blackout service multiplier).
- Blackout exposure is reported in controller-ticks as `blackout_exposure_ms`.
- This is a sensitivity model, not a physical measurement. A 100 ms pause is only 10% of one tick, so effects are intentionally modest at this resolution.

## Protocol

- 250 vehicles, 3 controllers, 15 RSUs, hotspot 5, 200 ticks.
- Target utilization: `{0.74, 0.85, 0.95}` via `target_util` (mu derived by the simulator).
- Blackout: `{0, 10, 32, 100}` ms.
- Policies: B1 greedy budget-2, B2 threshold, B4 DQN.
- B4 tuning budget: 50 episodes per cell × 5 training seeds (0–4); explicit and documented, not tuned per cell.
- Eval seeds: 100–104.
- Bootstrap 95% CIs over training-seed units (B4) or eval-seed units (baselines), 2,000 resamples.

## Jain results (mean [95% CI])

| Utilization | Blackout | B1 budget-2 | B2 threshold | B4 DQN |
|---:|---:|---:|---:|---:|
| 0.74 | 0 ms | 0.863 [0.755,0.955] | 0.899 [0.863,0.936] | 0.706 [0.655,0.752] |
| 0.74 | 10 ms | 0.863 [0.755,0.955] | 0.899 [0.863,0.936] | 0.706 [0.655,0.752] |
| 0.74 | 32 ms | 0.864 [0.755,0.955] | 0.898 [0.863,0.934] | 0.781 [0.770,0.792] |
| 0.74 | 100 ms | 0.864 [0.755,0.956] | 0.894 [0.864,0.924] | 0.796 [0.694,0.864] |
| 0.85 | 0 ms | 0.916 [0.791,0.990] | 0.960 [0.943,0.977] | 0.686 [0.546,0.805] |
| 0.85 | 10 ms | 0.916 [0.791,0.990] | 0.960 [0.943,0.977] | 0.686 [0.546,0.805] |
| 0.85 | 32 ms | 0.917 [0.791,0.990] | 0.960 [0.944,0.977] | 0.862 [0.819,0.905] |
| 0.85 | 100 ms | 0.917 [0.792,0.990] | 0.972 [0.959,0.985] | 0.770 [0.709,0.830] |
| 0.95 | 0 ms | 0.931 [0.816,0.992] | 0.980 [0.969,0.987] | 0.891 [0.778,0.974] |
| 0.95 | 10 ms | 0.931 [0.816,0.992] | 0.980 [0.969,0.987] | 0.891 [0.778,0.974] |
| 0.95 | 32 ms | 0.932 [0.816,0.992] | 0.980 [0.969,0.987] | 0.832 [0.763,0.900] |
| 0.95 | 100 ms | 0.932 [0.816,0.992] | 0.980 [0.969,0.987] | 0.789 [0.682,0.906] |

Operational metrics at 100 ms (means):

| Utilization | Policy | Max-controller util | Overload tick fraction | Migrations | Blackout exposure (ms) |
|---:|---|---:|---:|---:|---:|
| 0.74 | B2 | 2.906 | 0.701 | 14.0 | 1400 |
| 0.74 | B4 | 2.924 | 0.685 | 39.0 | 3896 |
| 0.85 | B2 | 2.990 | 0.934 | 3.4 | 340 |
| 0.85 | B4 | 2.988 | 0.704 | 17.0 | 1704 |
| 0.95 | B2 | 2.996 | 0.963 | 2.4 | 240 |
| 0.95 | B4 | 2.998 | 0.761 | 23.2 | 2320 |

## Interpretation

- **No bounded positive result appeared.** B2 threshold beats B4 DQN in every utilization × blackout cell; B4 also uses far more migrations and therefore far more blackout exposure.
- B1 budget-2 uses only 2 migrations but has much lower Jain than B2 at these targets; at the stress settings B2 is the strongest policy.
- Blackout 0–100 ms does not flip the ranking. The effects are small in this tick resolution; the untested risk is a physical blackout much larger than 100 ms or a mechanism with stronger service disruption.
- B4's non-monotonic behavior across blackout cells is training variance, not a reliable blackout benefit.
- This supports the thesis as a **cost-aware regime map**: the nominal regime is already dominated by tuned heuristics, and the tested stress regime does not rescue the learned policy.

## Limits and next

- Blackout is an uncalibrated sensitivity model; the fractional pause at 100 ms is modest relative to 1-second ticks. Tier-2 measurement remains necessary.
- B4 had only a 50-episode budget per cell; this is documented, but it is a limited learned-policy tuning budget.
- Next: decide whether to run the oracle/ILP only for cells that matter, clean up/remove p95, and begin the thesis framing around the regime map and negative result. Real map remains a held-out test, not the next experiment.
