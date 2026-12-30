# LuST real-map trace replay — first working smoke

**Date:** 2026-12-30  
**Trace:** `02-methodology/realmap/data/lust_64800_60s.csv` (60 s at 18:00, `--scale 3`, 15 RSUs from top-degree LuST junctions)  
**Raw loads:** `02-methodology/realmap/data/lust_64800_60s_loads.json`

## Pipeline

1. `extract_sumo_trace.py` ran LuST on WSL via TraCI:
   - 35,537 trace rows, 15 RSUs
   - mean 592.3 vehicle records/tick (includes all active vehicle IDs at that tick)
   - 131 RSU handovers across the 60 s window
2. `build_trace_loads.py` converted the trace into:
   - per-tick RSU vehicle counts `counts[60,15]`
   - per-tick controller handover counts `handover_in[60,3]`
   - RSU→controller mapping: 15 RSUs sorted by x, 5 per controller
3. `sim/trace_env.py` (`TraceSDVNEnv`) replays the trace in the existing tick/env/action/metrics contract.

## Smoke result (single eval, 60 s, 592 mean vehicles/tick)

| Policy | Load Jain | Queue Jain | Migrations | Overload fraction |
|---|---:|---:|---:|---:|
| B0 static | 0.851 | 0.663 | 0 | 0.261 |
| B1 greedy | 0.928 | 0.870 | 5 | 0.317 |
| B2 threshold | 0.880 | 0.842 | 6 | 0.350 |
| B6 Marwein-style | 0.906 | 0.832 | 3 | 0.361 |

**Direction on this small LuST window:** B1 still ranks first; B6 is second; B2/B0 below. This is a smoke test (60 s, one window, no B4 training on trace yet), not a final held-out claim.

## Next

- Extract a longer LuST window (e.g. 10–30 min) and a held-out time window.
- Train/evaluate B4 on the trace-backed environment; keep B1/B2/B6 comparisons.
- Report real-map vs Tier-1 ranking and limitations.
