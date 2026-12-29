# Literature verification — 2026 MARL-PPO SDVN competitor

**Date:** 2026-12-28  
**Source:** OpenAlex record for DOI `10.1109/TVT.2026.3654411` (free metadata API; abstract recovered from `abstract_inverted_index`).  
**Title:** *Multi-Agent Reinforcement Learning for Efficient Load Balancing in 6G SDN Vehicle Networks*  
**Authors:** Mohamed Amine Hechmi; Sonia Ben Rejeb; Nidal Nasser; Sami Tabbane.  
**Venue:** IEEE Transactions on Vehicular Technology, 2026.

## Verified abstract-level classification

- Uses **MARL with PPO**, not a recurrent DQN policy.
- Targets **load balancing in 6G SDN vehicular networks** and controller overload/resource allocation.
- Reward design accounts for **latency, variance, and energy efficiency**; each agent adjusts policies from real-time network states.
- Evaluation uses **synthetic random flow traffic in Colab**, with V2V communication scenarios and comparison against **DRL-DDPG**.
- The abstract does **not** state switch-controller migration as the action, does not identify a recurrent/sequence encoder, and does not report migration-cost/re-migration guard rails.

## Consequence for the thesis gap

This is the closest recent vehicular RL competitor and must be cited explicitly. It blocks any claim that RL-based load balancing in 6G SDVN vehicular networks is absent.

The defensible remaining intersection is narrower: a **recurrent learned controller policy for explicit switch/RSU-to-controller migration** under a declared mobility model and partial local observability, with migration cost, re-migration, and handover-induced behavior reported separately.

**Evidence level:** abstract-level primary metadata, not full-text verification of the action space or experimental details. A full-text read remains required before final wording.
