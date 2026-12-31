# Blackout calibration — Tier-2 gaps vs Tier-1 sweep

**Date:** 2026-12-31  
**Data:** LuST 08:00 175 s, seeds 100–104, target util 0.95. B4 = seed-0 50-ep policy.

## Calibration anchors

- Tier-2 controller re-point gaps: `15.7 ms` (B4 replay, max `39.6`) and `24.5 ms` (15-AP scale).
- Tier-2 station handover gap: `~229 ms`.
- Sweep: `0, 8, 16, 25, 32, 115, 229, 458, 1000 ms`; `migration_blackout_ms` is the sub-second service-pause parameter.

## Results

| bms | B1 Jain | B1 served | B4 Jain | B4 served |
|---:|---:|---:|---:|---:|
| 0 | 0.9438 | 0.806 | 0.8011 | 0.763 |
| 8 | 0.9438 | 0.806 | 0.8051 | 0.764 |
| 16 | 0.9438 | 0.806 | 0.8052 | 0.764 |
| 25 | 0.9438 | 0.805 | 0.8052 | 0.764 |
| 32 | 0.9438 | 0.805 | 0.8175 | 0.774 |
| 115 | 0.9438 | 0.805 | 0.8150 | 0.775 |
| 229 | 0.9437 | 0.805 | 0.8164 | 0.767 |
| 458 | 0.9437 | 0.804 | 0.8199 | 0.757 |
| 1000 | 0.9445 | 0.803 | 0.8343 | 0.713 |

## Reading

- At calibrated Tier-2 controller gaps (`16–25 ms`) both policies are effectively unchanged.
- B1 Jain is flat across six orders of magnitude; **Jain is not a responsive blackout metric**, confirming the earlier limitation.
- `served_fraction` responds for B4 only at extreme pause (`1000 ms`, `0.713`); B1 remains stable (`0.803`).
- B4 Jain at `1000 ms` rises (`0.834`) while served fraction collapses — Jain alone is misleading.
- Conclusion: report blackout as an uncalibrated sensitivity axis / limitation; do not claim a blackout contribution.
