# B1 invariance diagnostic

**Date:** 2026-12-29  
**Question:** Why is B1 budget-2 load Jain exactly 0.965 across all blackout cells?  
**Raw results:** `02-methodology/sim/b1-invariance-diagnostic-results.json`  
**Runner:** `02-methodology/agents/b1_invariance_diag.py`

## Diagnostic

- 250 vehicles, 3 controllers, 15 RSUs, 200 ticks, eval seeds 100–104.
- B1 budget-2, utilization {0.74, 0.85, 0.95}, blackout {0, 10, 32, 100, 1000} ms.
- Logged migration events, migration cost, blocked-after-budget count, load Jain including and excluding migration overhead, queue Jain, overload fraction, max-load ratio.

## Result

- **Migration events are identical across all blackout levels for each utilization:** same ticks, switches, targets, and total cost (`10.35`).
- B1 executes exactly 2 migrations and has `blocked_after_budget = 0` in all cells.
- `load_jain_excl_migration = 0.9650 ± 0.0039` at both 0.74 and 0.95, independent of blackout.
- Queue Jain changes with blackout:
  - 0.74: `0.788 → 0.796` at 1000 ms
  - 0.85: `0.492 → 0.507`
  - 0.95: `0.513 → 0.534`
- Overload tick fraction at 0.95 changes `0.252 → 0.278` at 1000 ms.

## Explanation

B1 is blackout-blind by construction: its decision uses offered per-switch load (`zone_veh × rate × rsu_weight`), not queue or service state. Because blackout affects service only, B1 takes exactly the same early two migrations in every blackout cell. Load Jain is computed on offered load, so it cannot see the service-side blackout effect. Queue Jain and overload fraction do change, as expected.

This is **not a bug**; the earlier constant 0.965 is a consequence of evaluating a blackout-blind, load-based metric for a blackout-blind policy. Do not claim blackout sensitivity for B1. Use queue-based/operational metrics for blackout claims.

## Consequence

- Keep the B1 budget-2 result as a nominal load-balancing policy, not a blackout-robust policy.
- Report mean ± CI across eval seeds for B1; include `jain_load_excl_migration_mean`, `queue_jain_mean`, `overload_tick_fraction`, and `max_controller_load_ratio_mean`.
- Blackout claims should be based on queue/overload metrics and/or a blackout-aware policy, not load Jain.
