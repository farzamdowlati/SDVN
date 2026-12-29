# Investigation plan — why classical greedy beats DQN/LSTM

**Date:** 2026-12-28  
**Trigger:** multi-episode pilot B4 Jain 0.814 / B5 0.748 vs B1 greedy 0.861.  
**Method:** systematic-debugging: measure before fixing; no tuning until the failing mechanism is identified.

## Investigation list

| ID | Hypothesis | Prediction / probe | Priority |
|---|---|---|---|
| H1 | Vehicle/user count is in the wrong operating regime | Sweep vehicle density at fixed `mu` and with derived `mu`; inspect demand, utilisation, queue/latency, and policy spread. | High |
| H2 | Observation scale is wrong for the Q-network | Measure per-feature ranges; test normalized observation variant if raw ranges differ by orders of magnitude. | High |
| H3 | Candidate action slots change switch identity as load ranking changes | Trace `_action_table()` across consecutive ticks; measure slot-to-switch churn. A high churn rate means the agent cannot learn stable switch identities. | Critical |
| H4 | Observation lacks the switch-level information needed to choose the action | Compare action table with `obs` fields; check whether the agent can distinguish candidate switches at all. | Critical |
| H5 | Reward signal is too weak/noisy for the policy difference | Measure per-step reward distribution, Q-value spread, and reward difference between B0/B1/B2/B4/B5. | High |
| H6 | Training budget/exploration is insufficient | Train longer on one seed; compare with 3-episode pilot; inspect epsilon and replay updates. | Medium |
| H7 | LSTM forecast is not useful | Compare forecast MSE against a persistence baseline; inspect whether B5's forecast adds information over current state. | Medium |
| H8 | Evaluation protocol is misleading | Verify greedy evaluation uses the same action mask and fresh seeded environments; check whether trained policy collapses to near-random/greedy behavior. | High |

## Immediate probe order

1. H1: density/service sweep (fast, no learning).
2. H3/H4: action-table churn and observation/action information audit.
3. H2/H5: feature/reward/Q scale audit.
4. H7: forecast vs persistence audit.
5. H6/H8: selected longer-training and policy-behavior checks only after structural causes are clear.

## Decision rule

Do not change learning hyperparameters until H3/H4 (action identity and observability) are resolved or ruled out. A policy cannot learn a stable action if the same action slot points to different switches and the observation does not identify them.
