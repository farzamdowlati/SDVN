# Agent pilot — 2026-12-28

**Purpose:** verify that B4 (stacked-window DQN) and B5 (LSTM forecast → DQN) integrate with the repaired Tier-1 simulator and produce finite, serializable results. This is a pipeline check, not a thesis result.

## Setup

- Scenario: 150 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot multiplier 5.0, 300 ticks.
- Seeds: 0, 1, 2.
- Models: B4 masked stacked-window DQN; B5 explicit LSTMCell forecaster feeding masked DQN.
- Training: one episode per seed, online replay, epsilon decay; this is deliberately too short for a performance claim.

## Pilot aggregate

| Model | Jain mean | p95 response | Packet loss | Migrations | Migration cost |
|---|---:|---:|---:|---:|---:|
| B4 DQN | 0.820 | 1.33 | 0.000 | 89.3 | 385.4 |
| B5 LSTM→DQN | 0.809 | 1.00 | 0.000 | 85.7 | 369.8 |

For context, the same scenario's classical baselines (from `latency-sensitivity-results.json`) are: B0 Jain 0.348/p95 4.00; B1 Jain 0.853/p95 1.00; B2 Jain 0.614/p95 2.00; B3 Jain 0.786/p95 1.67.

## What this verifies

- Both agent paths run end-to-end with the frozen seven-action mask.
- DQN and LSTM forecast losses are finite.
- Agent results can be serialized with the same metric contract as B0–B3.

## What it does not show

- No claim that B4 or B5 beats B0–B3.
- Neither agent is adequately trained in a one-episode pilot; migration churn remains high and fairness is below B1.
- The LSTM forecast target still uses raw load units and needs normalized training/sweep work.

**Next required work:** multi-episode training, fixed evaluation seeds, normalized forecasting targets, parameter sweeps, and a manifest-driven comparison table.
