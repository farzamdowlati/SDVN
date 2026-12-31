# Response to Z.ai review — corrected matched-action table

**Date:** 2026-12-31

Z.ai's review assumed the full-action B4 cell was not run. It **has been run** (`2026-12-31-21-matched-action-space.md`), and B1|top-3 Jain already exists.

## Corrected table (LuST 08:00 / 175 s, util 0.95)

| Policy | Top-3 action set | Full RSU action set |
|---|---:|---:|
| B1 greedy | **0.9438 ± 0.005** (5 eval seeds) | **0.9858** (5 eval seeds) |
| B4 DQN | **0.8367 ± 0.0378** (5 train seeds × 5 eval) | **0.7800 ± 0.0469** (5 train seeds × 5 eval) |
| Behavior cloning of B1 (current obs) | 0.914 rollout | not run |

## Decomposition

- Action-space cost for B1: `0.9858 - 0.9438 = 0.0420` Jain.
- Optimization gap within top-3: `0.9438 - 0.8367 = 0.1071`.
- Optimization gap within full: `0.9858 - 0.7800 = 0.2058`.
- B4 gets **worse** with the full action set (`-0.0567`), while B1 gets better (`+0.0420`).
- BC confirmation: `diagnose_b4.py` used `TraceSDVNEnv` default top-3 action set; BC current obs and `+loads` are top-3, not full.

## Status

- Z.ai step 1 (B1|top-3 Jain): already available.
- Z.ai step 3 (B4 full action): already run, 5 train × 5 eval seeds, 50 episodes, same hyperparameters/budget.
- Z.ai step 2 (write around filled table): next.
- No further experiment needed; negative result is clean: same observations/actions/cost model, full-action B1 still wins (`0.986` vs `0.780`).
