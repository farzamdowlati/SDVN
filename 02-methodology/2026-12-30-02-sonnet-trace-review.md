---
title: "Sonnet-5.5 review: LuST trace replay"
date: 2026-12-30
tags: [thesis, advisor, sdvn, sumo]
model: claude-sonnet-5-5
reasoning_effort: high
---

# Sonnet-5.5 review: LuST trace replay

**1) BLOCKERS/WHY**
- `trace_env._mobility` replays `handover_in` per *static* controller (`rsu_ctrl` at build time). After a migration, bursts still land on the old owner, whereas `SDVNEnv` uses `last_ctrl`. Migration therefore cannot move handover load, which invalidates every result for handover-driven imbalance.
- Fix: store `handover_by_rsu[T,R]` and aggregate with `np.bincount(last_ctrl, weights=…)`.
- `_demand` override drops `self.handover_rate = 0.7*… + 0.3*handover_in`. Observation feature 5 stays 0, so agents (especially the recurrent ones) lose the storm signal.

**2) BUGS**
- `TraceSDVNEnv.reset` calls `super().reset()`, which already runs `_obs()` and appends to `history`. The second `_obs()` appends a duplicate row, and the first obs used the wrong `rsu_ctrl`/`zone_veh`.
- `build_trace_loads`: `ticks` come only from rows that exist. Zero-vehicle seconds vanish, so trace index ≠ SUMO time.
- `R % K` is unchecked; `np.repeat` yields a wrong-length `rsu_ctrl`.
- `rsu_id == ""` (no `--rsu-file`) raises `KeyError` in `idx[rid]`.
- Nearest-RSU assignment has no hysteresis, whereas the synthetic env uses 10%. Boundary flapping inflates handovers, so synthetic and trace are not comparable.
- `extract_sumo_trace`: `--begin>0` starts SUMO with an empty network (cold start, no warm-up). `traci.close()` is not in `finally`. `math` and `sys` are unused. `getRoadID` returns internal `:` edges.
- `mu_override` falls back to the synthetic formula if the trace is empty (mu=0).

**3) ASSUMPTIONS/OVERCLAIMS**
- RSU positions are synthetic, with no coverage radius, so "real-map" holds only for mobility. Demand is still a constant 0.2 msgs/vehicle Poisson.
- Entry registrations are not counted as handovers.
- `target_util=0.95` and a mu averaged over the whole window differ from the 0.8 synthetic setup. Results are not comparable without a matched sweep.
- Seeds vary only Poisson arrivals; the trace is fixed, so train/test on one window is not generalization.
- The 300 s default window is a short, possibly non-stationary slice.
- The RSU file must be in SUMO net coordinates (offset).

**4) NEXT FIX**
- Switch to per-RSU handover arrays routed through `last_ctrl`.
- Restore the EWMA update.
- Remove the duplicate `_obs()` in reset.
- Add a hysteresis option when building loads.
- Keep zero-count ticks (reindex by `begin..end`).
- Use a warm-up window.
- Add a test: migrate one RSU and assert its handover burst follows the new controller.
