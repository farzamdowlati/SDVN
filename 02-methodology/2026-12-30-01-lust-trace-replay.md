# LuST real-map trace replay — corrected after Sonnet review

**Date:** 2026-12-30  
**Trace:** `02-methodology/realmap/data/lust_64800_60s.csv` (60 s at 18:00, `--scale 3`, 15 RSUs, warm-up 10 s, hysteresis 0.1)  
**Raw loads:** `02-methodology/realmap/data/lust_64800_60s_loads.json`

## Corrections

- Handovers stored per RSU and mapped through `last_ctrl`; migration now moves handover load.
- Restored `handover_rate` EWMA in trace env.
- Removed duplicate `_obs()` from trace reset.
- Kept zero-vehicle ticks by reindexing full tick range.
- Added R/K divisibility and empty-RSU validation; extractor warm-up/hysteresis/finally-close.
- Added `test_trace_env.py` migration-follow and reset-history tests; all env/trace tests pass.

## Pipeline

1. `extract_sumo_trace.py` ran LuST on WSL via TraCI:
   - 46,194 trace rows, 15 RSUs, 61 ticks
   - mean 757.3 vehicle records/tick
   - 94 RSU handovers across the window (with hysteresis/warm-up)
2. `build_trace_loads.py` converted the trace into:
   - per-tick RSU vehicle counts `counts[61,15]`
   - per-tick per-RSU handover counts `handover_by_rsu[61,15]`
   - per-tick controller handover counts `handover_in[61,3]`
   - RSU→controller mapping: 15 RSUs sorted by x, 5 per controller
3. `sim/trace_env.py` (`TraceSDVNEnv`) replays the trace in the existing tick/env/action/metrics contract.

## Smoke result (single eval, 60 s)

| Policy | Load Jain | Queue Jain | Migrations |
|---|---:|---:|---:|
| B0 static | 0.808 | 0.603 | 0 |
| B1 greedy | 0.929 | 0.882 | 6 |
| B2 threshold | 0.865 | 0.779 | 8 |
| B6 Marwein-style | 0.896 | 0.724 | 2 |

**Direction on this small LuST window:** B1 still ranks first; B6 second; B2/B0 below. This is a smoke test (60 s, one window, no B4 training on trace yet), not a final held-out claim.

## Next

- Extract a longer LuST window (e.g. 10–30 min) and a held-out time window.
- Train/evaluate B4 on the trace-backed environment; keep B1/B2/B6 comparisons.
- Report real-map vs Tier-1 ranking and limitations.
