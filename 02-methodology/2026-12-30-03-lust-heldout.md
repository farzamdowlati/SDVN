# LuST held-out 08:00 window — baseline replay

**Date:** 2026-12-30  
**Trace:** `02-methodology/realmap/data/lust_28800_175s.csv` (08:00 window, `--scale 3`, 175 s after warm-up/hysteresis, trimmed at last complete tick)  
**Loads:** `02-methodology/realmap/data/lust_28800_175s_loads.json`

## Facts

- 271,708 trace rows; 175 ticks; 15 RSUs.
- Mean 1,552.6 vehicle records/tick; 657 RSU handovers across the window.
- RSU→controller mapping: 15 RSUs sorted by x, 5 per controller.
- Same trace-backed env contract; warm-up 10 s; hysteresis 0.1.

## Baseline result

| Policy | Load Jain | Queue Jain | Migrations |
|---|---:|---:|---:|
| B0 static | 0.782 | 0.657 | 0 |
| B1 greedy | 0.940 | 0.938 | 9 |
| B2 threshold | 0.889 | 0.814 | 9 |
| B6 Marwein-style | 0.912 | 0.831 | 2 |
| B4 DQN (5 seeds, 50 ep) | 0.837 ± 0.038 | 0.747 ± 0.057 | 17.1 |

**Result:** B1 remains first on the held-out real-map window; B6 second, B2 third, B4 fourth, B0 last. B4 also uses more migrations (17.1) and overload fraction 0.315. Training/eval setup: 5 train seeds, 5 eval seeds, 50 episodes; file `lust_28800_175s_b4_results.json`.

## Caveat

The 08:00 trace had to be trimmed at tick 28974 because the SUMO extraction hit the command timeout mid-final-tick. It is a real-map held-out check, not yet a complete final benchmark.
