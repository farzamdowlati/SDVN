# Multi-episode agent pilot — 2026-12-28

**Purpose:** test whether B4/B5 trained over multiple episodes can outperform classical policies under a fixed scenario and deterministic greedy evaluation.

## Setup

- Scenario: 150 vehicles, 3 controllers, 15 RSUs, `mu_override=45`, hotspot multiplier 5.0, 200 ticks.
- Seeds: training seeds 0, 1, 2; evaluation seeds 0, 1, 2.
- Training: 3 episodes per seed, online replay, epsilon decay, greedy evaluation on fresh seeded environments.
- B4: masked stacked-window DQN.
- B5: normalized LSTM forecast → masked DQN.

## Results

| Policy | Jain mean | p95 response | Packet loss | Migrations | Migration cost |
|---|---:|---:|---:|---:|---:|
| B0 static | 0.348 | 4.00 | 0.0582 | 0.0 | 0.0 |
| B1 greedy | 0.861 | 1.00 | 0.0000 | 64.3 | 276.8 |
| B2 threshold | 0.575 | 2.33 | 0.0000 | 1.7 | 8.1 |
| B3 random | 0.806 | 1.33 | 0.0000 | 65.7 | 283.3 |
| B4 DQN | 0.814 | 1.11 | 0.0000 | 23.9 | 103.4 |
| B5 LSTM→DQN | 0.748 | 2.00 | 0.0013 | 23.6 | 103.6 |

## Interpretation

- B4 is closer to B1 but still below B1 on Jain; it uses fewer migrations/cost than B1.
- B5 is worse than B4 on both Jain and p95 in this pilot.
- Neither agent demonstrates a benefit over classical methods yet.
- Do not run the full expansion matrix until training diagnostics explain whether the issue is exploration, replay/target learning, forecast usefulness, or reward/observation scale.

## Next diagnostic questions

1. Is epsilon still too high during evaluation? Evaluation forces greedy mode, so check training epsilon and Q-value spread.
2. Is the DQN learning signal sufficient? Inspect per-episode reward, DQN loss, forecast loss, migration count, and action distribution.
3. Does the LSTM forecast improve next-load prediction over a naive persistence baseline? Compare forecast MSE against persistence.
4. Does B5 fail because the forecast is fed as an unhelpful extra input, or because the DQN is under-trained?
