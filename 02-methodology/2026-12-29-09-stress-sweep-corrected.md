# Stress sweep — corrected after Sonnet code review

**Date:** 2026-12-29  
**Purpose:** rerun the utilization × blackout stress sweep after fixing the blocking issues in `2026-12-29-08-sonnet-code-review.md`.  
**Raw results:** `02-methodology/sim/stress-sweep-corrected-250v-results.json`  
**Runner:** `02-methodology/agents/stress_sweep.py`

## Code corrections applied

1. **Handover attribution:** `_mobility` now assigns handover bursts to `last_ctrl`, not static `rsu_ctrl`.
2. **RNG streams:** init, arrivals, telemetry, and policy RNGs are separate; `reset()` re-seeds them, so repeated reset is deterministic.
3. **Cached action table:** `step()` decodes against the table from the observation that the policy saw, not a freshly rebuilt one.
4. **Physical migration load:** migration cost is injected as message-equivalent load on the target controller.
5. **Utilization sizing:** `mu` now includes expected handover burst load; realized utilization is reported.
6. **Blackout redesign:** full-stop service loss `mu × ms/1000` using fractional service credits; tick = 1 simulated second; tested to reduce service.
7. **Metrics:** `jain_mean` is now load/capacity-based Jain; queue Jain is separate; added realized utilization, max-controller load ratio, mean/p50 response time.
8. **B1/B2 alignment:** B1 uses weighted per-switch load including `rsu_weight`, waits one observation window before acting; B2's hot-controller choice matches the candidate table's queue-based hot controller.
9. **Queue order:** serve first, then cap/drop newest requests.

## Protocol

- 250 vehicles, 3 controllers, 15 RSUs, hotspot 5, 200 ticks.
- Target utilization {0.74, 0.85, 0.95}; realized ~0.74/0.85/0.95.
- Blackout {0, 10, 32, 100, 1000} ms.
- Policies: B1 greedy budget-2, B2 threshold, B4 DQN (50-episode budget per cell, 5 train seeds, 5 eval seeds).
- Bootstrap 95% CIs over training-seed units (B4) or eval-seed units (baselines).

## Corrected Jain results

| Utilization | Blackout | B1 budget-2 | B2 threshold | B4 DQN |
|---:|---:|---:|---:|---:|
| 0.74 | 0 ms | 0.965 | 0.918 | 0.927 |
| 0.74 | 10 ms | 0.965 | 0.918 | 0.954 |
| 0.74 | 32 ms | 0.965 | 0.926 | 0.943 |
| 0.74 | 100 ms | 0.965 | 0.938 | 0.937 |
| 0.74 | 1000 ms | 0.965 | 0.963 | 0.956 |
| 0.85 | 0 ms | 0.965 | 0.955 | 0.925 |
| 0.85 | 10 ms | 0.965 | 0.949 | 0.944 |
| 0.85 | 32 ms | 0.965 | 0.953 | 0.932 |
| 0.85 | 100 ms | 0.965 | 0.949 | 0.946 |
| 0.85 | 1000 ms | 0.965 | 0.956 | 0.944 |
| 0.95 | 0 ms | 0.965 | 0.917 | 0.909 |
| 0.95 | 10 ms | 0.965 | 0.914 | 0.897 |
| 0.95 | 32 ms | 0.965 | 0.920 | 0.914 |
| 0.95 | 100 ms | 0.965 | 0.914 | 0.886 |
| 0.95 | 1000 ms | 0.965 | 0.951 | 0.887 |

Operational metrics at selected cells:

| Utilization | Blackout | Policy | Max load ratio | Overload frac | Migrations |
|---:|---:|---|---:|---:|---:|
| 0.95 | 0 ms | B1 budget-2 | 1.140 | 0.252 | 2.0 |
| 0.95 | 0 ms | B2 | 1.264 | 0.204 | 42.2 |
| 0.95 | 0 ms | B4 | 1.291 | 0.325 | 39.4 |
| 0.95 | 1000 ms | B1 budget-2 | 1.140 | 0.278 | 2.0 |
| 0.95 | 1000 ms | B2 | 1.181 | 0.492 | 30.4 |
| 0.95 | 1000 ms | B4 | 1.353 | 0.486 | 26.8 |

## Interpretation

- **No bounded positive result.** After the corrected fixes, B1 budget-2 (`0.965`) remains the strongest Jain policy in every cell; B4 never beats it and often uses many more migrations.
- Realized utilization now matches the target setting (0.741/0.851/0.951), so the mis-sized utilization issue is fixed.
- Blackout up to 1000 ms does not change the ranking. At high utilization, 1000 ms blackout worsens overload fraction for B2/B4 but not B1; B4 still loses.
- The corrected stress sweep supports the **cost-aware regime map / negative-result** framing: under this action space and model, a simple budgeted greedy controller is robust across the tested utilization/blackout grid.
- Do not use the previous stress or oracle results; the previous sweep and oracle were invalidated by the review. The oracle still needs rebuilding before any headroom claim.

## Remaining limitations

- B4's budget is only 50 episodes/cell and B2 is not tuned on training seeds; the review's fairness/tuning point is only partly addressed.
- Paired hierarchical bootstrap over train/eval seeds and ≥20–30 eval seeds remain future work.
- Oracle needs rebuilding for the corrected load-based metric and policy trajectories.
