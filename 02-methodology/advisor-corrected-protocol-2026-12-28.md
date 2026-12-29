# Advisor-corrected protocol sweep — 250 vehicles / μ=45

**Date:** 2026-12-28  
**Purpose:** rerun the comparison in a utilization-valid regime with disjoint train/eval seeds and training-seed-level uncertainty.

## Protocol

- 250 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot 5, 200 ticks.
- Utilization: total `0.74`; max controller `1.47`.
- Training seeds 0–9; evaluation seeds 100, 101, 102 (disjoint from training).
- 10 training episodes per training seed.
- Uncertainty: 95% CI over independent training-seed units (10 for learned policies; 3 for deterministic classical policies).
- Raw results: `02-methodology/sim/agent-sweep-250v-mu45-protocol-results.json`.

## Result

| Policy | Jain (mean ± 95% CI) | p95 | Overload ticks | Migrations |
|---|---:|---:|---:|---:|
| B0 static | 0.343 ± 0.003 | 4.00 | 198.3 | 0.0 |
| B1 greedy | 0.956 ± 0.017 | 4.00 | 502.0 | 60.3 |
| B2 threshold | 0.945 ± 0.036 | 4.00 | 511.0 | 8.3 |
| B3 random | 0.802 ± 0.029 | 4.00 | 387.3 | 67.0 |
| B4 DQN | 0.756 ± 0.073 | 4.00 | 392.9 | 39.9 |
| B5 LSTM→DQN | 0.829 ± 0.032 | 4.00 | 425.0 | 46.3 |
| R1 recurrent DQN | 0.629 ± 0.102 | 4.00 | 347.4 | 22.5 |

## Interpretation

- In the utilization-valid regime, **B2 threshold is a strong baseline**: Jain 0.945 with 8.3 migrations, nearly matching B1's 0.956 with 60.3 migrations.
- Learned policies do not beat the classical frontier here: B4 0.756, B5 0.829, R1 0.629.
- The previous 100v/μ=45 result was underloaded (total utilization 0.302), so its apparent advantage was optimistic and should not be used as a thesis claim.
- p95 is saturated at 4.00 for every policy in this regime; it does not discriminate. Use overload duration/ticks, max-controller load, migrations, and re-migration instead.
- This supports the advisor's warning: the meaningful comparison is a tuned heuristic/Pareto frontier in a proper operating regime, not untuned B1/B2 at low utilization.

## Next

1. Tune B2/hysteresis/migration-budget baselines and measure the Pareto frontier.
2. Increase training budget substantially before judging B4/B5; current 10-episode agents are likely undertrained.
3. Fix p95/metric presentation and report overload duration/max-controller load.
4. Test blackout as a swept sensitivity, not a single point.
