# Matched-action-space experiment (advisor-authorized final block)

**Date:** 2026-12-31  
**Data:** LuST 08:00 / 175 s; target util 0.95; B4 5 train seeds × 5 eval seeds, 50 episodes. Full action set = all 15 RSUs × 2 targets (31 actions) vs top-3 hottest-controller action set (7 actions). Mask verified in exploration, greedy selection, and target max (`agents/dqn.py`).

## Results

| Policy | Action set | Jain | served fraction | migrations | queue remaining |
|---|---|---:|---:|---:|---:|
| B1 greedy | top-3 | 0.9438 | 0.806 | 9.0 | — |
| B1 greedy | full | **0.9858** | 0.806 | 21.0 | 1353.0 |
| B4 DQN | top-3 | 0.8011* | 0.7627 | 22.2 | — |
| B4 DQN | full | 0.7800 ± 0.0469 | 0.7043 ± 0.0141 | 50.8 ± 11.4 | 998.7 ± 198.3 |

`*` B4 top-3 seed-0 policy; 5-seed LuST 08:00 summary is `0.8367 ± 0.0378`.

## Interpretation

- Full action set improves B1 substantially (`0.944 → 0.986`) but **does not improve B4** (`0.801 seeded → 0.780` mean across 5 seeds); B4 still trails B1 by a large margin and migrates far more (`50.8` vs `21`).
- Therefore action-space restriction is a real confound for the *B1-vs-B4 headline* (full B1 is stronger), but it does **not** explain B4's failure: B4 remains substantially behind B1 even when given the full action set.
- Consistent with the earlier restricted-B1 result and obs+loads failure: the evaluated B4 configuration has a policy/training/reward-design problem; exact cause remains unresolved.
- This was the last authorized experiment; per advisor stopping rule, **freeze research and write**.
