# Metric accounting + multi-window LuST check

**Date:** 2026-12-31  
**Machine:** Mac `.venv` (env/trace runs); Acer has no SUMO/scenario (`no_sumo`).

## Metric accounting

Added to `SDVNEnv.metrics()`:
- `offered_requests`
- `served_requests`
- `served_fraction`
- `queue_remaining`
- `accounting_residual`

Regression test `tests/test_accounting.py` checks identity `offered = served + dropped + queued` on two seeds. Result: residual `0.0`; example `offered=6904`, `served=6506`, `drops=314`, `queued=84`, `served_fraction=0.942`. `served_fraction` is a per-request service proxy, not throughput.

## B6 Marwein audit

- B6 uses only observable `env.queue` threshold and `env._rsu_load_est()`; legal `obs["action_map"]`; no oracle/future access; no direct state mutation outside `env.step()`.
- Seed 100 synthetic: B6 Jain `0.9538`, 17 migrations vs B1 `0.9659`, 37 migrations — distinct policy, not hidden B1.
- Verdict: genuine labeled policy-logic port; it is a strong baseline, not a learned result.

## Multi-window LuST results (5 eval seeds, target util 0.95)

### Window A — LuST 08:00, 175 s

| Policy | Jain | queue Jain | served frac | migrations |
|---|---:|---:|---:|---:|
| B0 | 0.7822 | 0.6438 | 0.6962 | 0.0 |
| B1 | 0.9438 | 0.9266 | 0.8056 | 9.0 |
| B2 | 0.8835 | 0.8002 | 0.8009 | 10.6 |
| B6 | 0.9123 | 0.8133 | 0.8045 | 2.0 |
| B4 (seed-0 policy) | 0.8011 | 0.7195 | 0.7627 | 22.2 |

### Window B — LuST 18:00, 60 s

| Policy | Jain | queue Jain | served frac | migrations |
|---|---:|---:|---:|---:|
| B0 | 0.8082 | 0.6156 | 0.7453 | 0.0 |
| B1 | 0.9391 | 0.8832 | 0.8292 | 5.6 |
| B2 | 0.8624 | 0.7742 | 0.8090 | 7.6 |
| B6 | 0.8952 | 0.7832 | 0.8214 | 2.6 |
| B4 (200-ep seed-0) | 0.9216 | 0.7728 | 0.8220 | 5.6 |

## Reading

- B1 is best on Jain and served fraction in both windows; ranking is stable for B1 > B6 on 175 s but **B4 beats B6 on 60 s** (rank reversal), showing window/scale sensitivity.
- B4 on 175 s is single train-seed 0 (mean `0.8011`); 5-seed B4 summary is `0.8367 [0.8xxx]`, so do not present seed-0 alone as the multi-seed result.
- Only **two** LuST windows are available locally. WSL is gone and Acer has no SUMO/scenario; a third independent window needs SUMO + LuST scenario installed on Acer (or supplied scenario files).

## Artifacts

- `sim/sdvn_env.py` metric additions
- `tests/test_accounting.py`
- `realmap/run_trace_baselines.py`
- `realmap/data/lust_28800_175s_baselines.json`
- `realmap/data/lust_64800_60s_baselines.json`
- `realmap/data/lust_64800_60s_b4_200ep_results.json`
