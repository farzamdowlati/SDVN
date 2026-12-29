# Synthetic realism ablations — moving hotspot, time features, platoon mobility

**Date:** 2026-12-29  
**Purpose:** Opus-ordered synthetic realism ablations, one factor at a time, before any real-map run.

## Setup

- 250 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5, 200 ticks.
- Train seeds 0,1,2; eval seeds 100,101,102.
- B4 DQN trained 50 episodes per condition.
- Comparators: B0, B1 greedy, B1 greedy budget-2, B2 threshold.
- Conditions:
  - `base`: static hotspot
  - `moving_hotspot`: hotspot block shifts one RSU every 25 ticks
  - `moving_hotspot_time_features`: moving hotspot + phase sin/cos in flat observation
  - `platoon`: platoon-correlated speed and starting positions (`platoon_corr=1.0`, size 5, spread 25 m)
- Raw results: `02-methodology/sim/realism-ablation-250v-results.json`.
- Runner: `02-methodology/agents/realism_ablation_sweep.py`.

## Results

| Condition | B0 Jain | B1 greedy | B1 budget-2 | B2 threshold | B4 DQN | Handover Fano |
|---|---:|---:|---:|---:|---:|---:|
| base | 0.343 | 0.956 | 0.960 | 0.945 | 0.777 | 0.97 |
| moving hotspot | 0.535 | 0.928 | 0.609 | 0.925 | 0.666 | 0.97 |
| moving + time features | 0.535 | 0.928 | 0.609 | 0.925 | 0.782 | 0.97 |
| platoon | 0.384 | 0.880 | 0.777 | 0.885 | 0.698 | 1.30 |

## Interpretation

- Moving hotspots degrade B4 (0.777 → 0.666) and make the budgeted greedy baseline much harder (0.960 → 0.609); B1 greedy and B2 remain near 0.92–0.93.
- Time/phase features recover B4 under moving hotspots (0.666 → 0.782), confirming that temporal features carry useful information—but B4 still remains below B1/B2 by ~0.14 Jain and uses many more migrations.
- Platoon-correlated mobility raises handover burstiness (Fano 0.97 → 1.30) and lowers all policies; B4 reaches 0.698 versus B1 0.880 and B2 0.885.
- The ablations still do not support a learned-policy advantage. The strongest claim available is diagnostic: time features help, but not enough; the handcrafted controllers remain stronger.
- Next: blackout sensitivity and metrics cleanup; then consider whether a learned method has a defensible niche (e.g. predictive migration under moving hotspots) or whether the thesis should be framed as a rigorous negative/benchmark result.
