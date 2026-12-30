# Post-review fixes: reset, B0, and rebuilt oracle

**Date:** 2026-12-29  
**Purpose:** complete Sonnet-5.5's next task after the corrected sweep: fix reset/training episodes, add tests, include B0, and rebuild the oracle on the corrected environment.

## Fixes

- `SDVNEnv.reset(reseed=True)`: evaluation resets remain deterministic; training loops now call `reset(reseed=False)` so episodes advance the RNG streams and differ.
- `mu` is computed after `rsu_weight` is rebuilt (reset ordering fixed).
- Added regression tests for handover attribution, reset reseed behavior, migration-load injection, and cached action table. 23 env tests pass.
- Stress sweep now includes B0 static; rerun with 5 training seeds, 5 eval seeds, 50-episode B4 budget, utilization {0.74,0.85,0.95}, blackout {0,10,32,100,1000} ms.
- Added `jain_load_excl_migration_mean` (Jain on base offered load before migration overhead) alongside `jain_mean`.

## Post-review stress results (Jain)

| Utilization | Blackout | B0 static | B1 budget-2 | B2 threshold | B4 DQN |
|---:|---:|---:|---:|---:|---:|
| 0.74 | 0 ms | 0.794 | 0.965 | 0.918 | 0.933 |
| 0.74 | 100 ms | 0.794 | 0.965 | 0.938 | 0.956 |
| 0.74 | 1000 ms | 0.794 | 0.965 | 0.963 | 0.952 |
| 0.85 | 0 ms | 0.794 | 0.965 | 0.955 | 0.952 |
| 0.85 | 100 ms | 0.794 | 0.965 | 0.949 | 0.945 |
| 0.85 | 1000 ms | 0.794 | 0.965 | 0.956 | 0.953 |
| 0.95 | 0 ms | 0.794 | 0.965 | 0.917 | 0.912 |
| 0.95 | 100 ms | 0.794 | 0.965 | 0.914 | 0.915 |
| 0.95 | 1000 ms | 0.794 | 0.965 | 0.951 | 0.871 |

Full 60-cell summary and operational metrics: `02-methodology/sim/stress-sweep-postreview-250v-results.json`.

Observations:

- B0 static is clearly below B1 budget-2, so there is real headroom for balancing: B0 load Jain 0.794 vs B1 0.965.
- B1 budget-2 (`0.965`) remains strongest overall; B4 never beats B1 and sometimes beats B2 (e.g. 0.74/100 ms, 0.956 vs 0.938), but not consistently.
- B4's non-monotone blackout behavior remains training variance.
- Repairing the reset bug changed B4 results, confirming the earlier B4 values were affected by repeated-episode seeding.

## Rebuilt oracle (optimistic max-load objective)

Rebuilt in `02-methodology/agents/oracle_headroom_v2.py`; raw results in `02-methodology/sim/oracle-headroom-v2-results.json`. It evaluates B0 and B1 trajectories at 0.74/0.95, blackout 0, eval seed 100, 100 ticks; oracle repartitions RSU base load each tick, ignoring cooldown, migration cost, handover burst, and dynamics.

| Utilization | Policy | Current max load ratio | Oracle max load ratio | Headroom |
|---:|---|---:|---:|---:|
| 0.74 | B0 | 0.919 | 0.476 | 0.443 |
| 0.74 | B1 budget-2 | 0.584 | 0.476 | 0.108 |
| 0.95 | B0 | 1.179 | 0.611 | 0.568 |
| 0.95 | B1 budget-2 | 0.749 | 0.611 | 0.139 |

Caveats: this oracle optimizes instantaneous base offered-load max ratio, excludes handover burst and migration overhead, and is an optimistic static bound. It is not a dynamic optimal policy or a queueing bound.

## Status

- Reset/training bug: fixed and tested.
- B0: included in the rerun.
- Oracle: rebuilt on corrected env (optimistic; caveats explicit).
- Old stress/oracle reports remain historical and should not be cited.
