# WP5 minimal seed-variance table

**Date:** 2026-12-31  
**Purpose:** minimal reporting table before thesis reframing; not the full WP5 matrix.

## Synthetic primary regime (250 vehicles, μ=45, util 0.95)

| Policy | Jain blackout 0 ms | Jain blackout 1000 ms |
|---|---:|---:|
| B0 static | 0.794 ± 0.017 | 0.794 ± 0.017 |
| B1 greedy (budget-2) | **0.965 ± 0.005** | **0.965 ± 0.005** |
| B2 threshold | 0.917 ± 0.044 | 0.951 ± 0.005 |
| B4 DQN | 0.905 ± 0.018 | 0.895 ± 0.044 |
| B6 Marwein | 0.960 | 0.963 |

B4 entry uses the 20-seed check; stress-grid suite B4 entry is `0.912 ± 0.021` / `0.871 ± 0.049`. B6 from 250v cells (5 eval seeds).

## Real-map windows (Jain mean ± std over eval seeds)

| Policy | LuST WSL 08:00 / 175 s | LuST WSL 18:00 / 60 s | LuST Acer 08:00 / 175 s | InTAS Acer 08:00 / 175 s |
|---|---:|---:|---:|---:|
| B0 | 0.782 ± 0.000 | 0.808 ± 0.000 | 0.807 ± 0.000 | 0.670 ± 0.000 |
| B1 | **0.944 ± 0.005** | **0.939 ± 0.009** | **0.943 ± 0.002** | **0.937 ± 0.005** |
| B2 | 0.884 ± 0.007 | 0.862 ± 0.007 | 0.884 ± 0.010 | 0.816 ± 0.022 |
| B6 | 0.912 ± 0.001 | 0.895 ± 0.002 | 0.912 ± 0.004 | 0.857 ± 0.004 |
| B4 | 0.837 ± 0.038* | 0.922† | — | 0.751† |

- `*` 5 train seeds × 5 eval seeds, 50 episodes.
- `†` single train seed, 200 episodes; not a seed-variance estimate.
- B4 500-episode LuST check: `0.816` (seed 0); B4 `+RSU loads` check `0.792`.
- Baselines `std` is across 5 eval seeds (demand/arrival noise), not training-seed variance.

## Reading for thesis

- B1 is first on every window; B2/B6/B4 do not beat it.
- B4 is below B1 in every window and below B2/B6 except the 60 s window (`0.922` vs B6 `0.895`), a rank reversal to report.
- B4 has real training-seed variance (`±0.038` on LuST 08:00); single-seed results must be labeled.
- This table is sufficient for the reframed comparative claim; full WP5 matrix can remain appendix/future work.
