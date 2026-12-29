# Oracle headroom — small-scale offline check

**Date:** 2026-12-29  
**Purpose:** after the stress sweep, estimate how much fairness headroom exists above the best classical policy.  
**Raw results:** `02-methodology/sim/oracle-headroom-250v-results.json`  
**Runner:** `02-methodology/agents/oracle_headroom.py`

## Method

- Exact branch-and-bound 3-way partition of the 15 RSU instantaneous loads.
- Oracle reassigns all RSUs every tick, ignoring migration cost, cooldown, and controller state, so it is an **optimistic upper bound**.
- Evaluated with B1 greedy budget-2 trajectories at 250 vehicles, target utilization 0.74 and 0.95, blackout 0, eval seeds 100–102.

## Result

| Utilization | Current load Jain (B1 budget-2) | Oracle load Jain | Jain headroom |
|---:|---:|---:|---:|
| 0.74 | 0.985 | 1.000 | 0.0152 |
| 0.95 | 0.985 | 1.000 | 0.0152 |

## Interpretation

- The offline oracle can almost perfectly balance instantaneous arrival load, but the current policy is already at 0.985; the optimistic headroom is only ~0.015 Jain.
- The actual queue Jain is lower (0.86–0.93 in the stress sweep) because of queue/backlog dynamics; the oracle is a load-partition bound, not a queueing bound.
- This supports the regime-map/negative-result framing: there is little fairness headroom left for a learned policy to win on Jain alone. The meaningful remaining axes are overload duration, max-controller load, migration count, and blackout exposure.
- Caveat: the oracle is computed on instantaneous static partitions, not a dynamic optimal policy; do not overstate it as a formal upper bound on queue-Jain.

## Metrics cleanup

- Added `response_time_mean` and `response_time_p50` to `sdvn_env.py` metrics.
- p95 is retained for compatibility but should not be a headline metric; tick granularity saturates it at 4.0.
