# Investigation findings — DQN gap

**Date:** 2026-12-28  
**Scope:** explain why B4/B5 trail B1 greedy before tuning hyperparameters.

## Evidence collected

### H1 — vehicle count / operating regime

Density sweep at `ticks=120`, `hotspot=5.0`, fixed service rate `mu=45` and derived `mu` shows vehicle count materially changes the policy ranking:

| Vehicles | Fixed mu B1 Jain | Fixed mu B2 Jain | Notes |
|---:|---:|---:|---|
| 25 | 1.000 | 1.000 | low-load, B1 and B2 both saturate fairness |
| 50 | 1.000 | 1.000 | same |
| 100 | 1.000 | 0.789 | B1 dominates |
| 150 | 0.858 | 0.388 | B2 collapses; B1 takes many migrations |
| 200 | 0.515 | 0.491 | high-load transition regime |
| 300 | 0.983 | 0.977 | near-saturated regime |
| 500 | 0.992 | 0.992 | queue/loss dominated |

Derived-`mu` runs have high packet loss (0.10–0.24) and less useful separation. User count is therefore a real scenario/calibration factor, but it is not the only cause.

### H3 — candidate action identity churn

Using the frozen action table, the number of slots whose `(switch, target)` mapping changes per tick is:

- B0 static: 1.62 slots/tick at 150 vehicles.
- B1 greedy: 2.43 slots/tick.
- B2 threshold: 1.35 slots/tick.
- Across densities: 1.25–2.42 slots/tick.

This is a relative-rank action space: slot 1 means the hottest candidate switch, not a fixed switch ID. That can be valid, but it makes the mapping state-dependent and raises the learning burden substantially because the observation does not include candidate switch identities or individual switch loads.

### H4 — observation lacks switch-level action context

`OBS_FIELDS` contains controller-level fields only: queue, arrival EWMA, service rate, overload flag, vehicles in controller zone, handover rate, ticks since migration. `_action_table()` maps slots to specific switches/targets, but this map is not in the observation. The agent cannot directly observe which switch each slot currently refers to, nor each candidate switch's load. B1/B2 read full environment state, creating an information asymmetry.

### H2/H5 — observation/reward scale and Q-network collapse

Feature ranges at 150 vehicles, `mu=45`, `hotspot=5`:

- queue: 0–135
- arrival EWMA: 0–65
- service rate: constant 45
- vehicles in zone: 0–61
- handover rate: 0–5.8
- ticks since migration: constant 100 in the no-migration trace

The reward signal strongly favors balancing: B1 reward sum `-58.6` versus B0 `-197.7`; B1 Jain `0.872` versus B0 `0.344`. The learning problem is not missing reward signal.

However, trained agents collapse to no-op:

- B4 trained checkpoint: 191/200 actions are action 0; Q spread ~3.8.
- B5 trained checkpoint: 180/200 actions are action 0; Q spread ~4.2.
- In a scratch normalized-state test over 10 episodes, B4 eval Jain improved from `0.684` raw to `0.836` normalized (B1 = `0.861`). This is a strong clue that raw feature scale is degrading Q-learning, although normalization alone has not yet surpassed B1.

### H7 — LSTM forecast usefulness

At the pilot scenario, the trained LSTM forecast MSE is `0.01824` versus persistence MSE `0.00933`. The forecast is currently worse than simply carrying the current load forward. B5 therefore has a second independent problem on top of the DQN scale issue.

### H6 — training budget

Longer B5 training (`10` episodes × `200` ticks, one seed) improved eval Jain from `0.748` to `0.792`, still below B1 `0.861`. Training budget is a contributor, not the primary structural cause.

## Ranked culprits

1. **Observation scale / Q-network collapse to no-op** — highest-confidence structural failure. Normalization is the first fix to implement.
2. **Missing switch/candidate context in observation** and state-dependent slot identities — likely limits learning; needs an action-information audit/fix after normalization.
3. **LSTM forecast worse than persistence** — must be fixed or B5 cannot outperform B4.
4. **Vehicle-count/regime choice** — affects policy ranking and must be pre-registered, but does not explain no-op collapse.
5. **Training budget** — contributes but is secondary.

## Decision

Implement normalized observations as an additive environment feature (`flat_norm`), keep raw `flat` for compatibility, make agent runners use normalized state, and re-run the same fixed pilot. Only after that should action-context or forecast changes be evaluated.
