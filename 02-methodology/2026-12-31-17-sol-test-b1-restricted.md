# Sol test — B1 restricted to B4 legal actions vs B4

**Date:** 2026-12-31  
**Data:** LuST 08:00 175 s, seeds 100–104; gamma `0.99`; paired bootstrap 20k over seeds.

## Results

| Quantity | B4 | B1 restricted | diff B1−B4 [95% CI] |
|---|---:|---:|---:|
| Discounted return | -44.82 | -33.13 | **+11.69 [8.72, 14.30]** |
| Jain component | -20.31 | -7.76 | +12.55 [11.03, 14.04] |
| cost component | -3.11 | -1.24 | +1.87 [1.43, 2.31] |
| overload component | -20.11 | -23.98 | -3.87 [-7.20, -1.40] |
| remig component | -1.29 | -0.15 | +1.14 [0.60, 1.68] |
| Jain mean | 0.8011 | 0.9438 | +0.1426 [0.1120, 0.1733] |
| migrations | 22.2 | 9.0 | -13.2 [-17.8, -8.8] |
| served fraction | 0.7627 | 0.8056 | +0.0429 [0.0240, 0.0618] |

## Reading

- A policy confined to B4’s legal action set (B1 restricted) beats B4 on **discounted return** and on Jain/cost/remig components; B4 only wins overload component. So there is a feasible better policy inside B4’s action space under B4’s returned reward.
- **Action-space restriction is real:** full B1’s preferred migration is outside B4’s top-3/hottest-controller action table on `154/175` ticks per episode (`88%`). Full B1 vs B4 is not apples-to-apples; B4 sees a much smaller action set.
- Even inside that restricted set, B4 fails to match restricted B1; combined with obs+loads DQN not improving, this supports optimization/reward failure, while keeping action-space restriction as a major confound.
