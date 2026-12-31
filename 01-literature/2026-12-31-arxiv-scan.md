# arXiv scan — SDVN / controller load balancing / switch migration

**Date:** 2026-12-31  
**Method:** key-less arXiv API via `tr`; 8 initial queries + 6 broader queries; 41 unique entries total (28 + 13).  
**Artifacts:** `/Users/farzam/.hermes/cache/scratch/arxiv_scan/ranked.json`, `broader_new.json`, PDF `2609.14107.pdf`.

## Most relevant papers

| Paper | Why it matters |
|---|---|
| **2609.14107** (2026-09) *Enhancing SDVN Performance via Policy-Driven Lightweight Control-Plane Resizing Strategies* | Closest match: multi-controller SDVN, control-plane overload from handovers/V2I, **threshold-based RSU offloading**, Mininet-WiFi/Ryu, no RL. Supports our deterministic-threshold finding. |
| **2504.17046** (2025-04) *Enhanced load balancing technique for SDN controllers: A multi-threshold approach with migration of switches* | Direct switch-migration baseline family: multi-level thresholds, migration cost, target controller/switch selection. Supports B2/B1 threshold policies. |
| **2410.16846 / 2401.05525** (2024) *Safe Load Balancing in SDN / Towards Safe Load Balancing based on CBF and DRL* | DRL-CBF safe load balancing; near-optimal vs NLP; explains why unconstrained DQN can be weak/unsafe. |
| **2612.34458** (2026-12) *Scaling SDN Control Planes with Multi-Agent Reinforcement Learning* | Recent MARL/IDDQN control-plane load balancing on Mininet, but WAN/Internet2, not vehicular. |
| **2609.03590** (2026-09) *From Prior-Guided Heuristics to Deployable Agents* | Demonstration/behavior-cloning/offline-RL for network control; aligns with our BC/prior-guided framing. |
| **2510.24869** (2025-10) *DRL Approach to QoS-Aware Load Balancing in 5G Cellular Networks* | PPO with Jain fairness/handover count in pure-Python simulator; counterpoint that policy-gradient RL can beat rule-based RAN baselines. |
| **2103.06579** (2021) *SDN Controller Load Balancing Based on RL* | Earlier RL switch-migration work; already in our literature context. |
| **1711.08659** (2017) *EASM: Efficiency-Aware Switch Migration* | Foundational migration-efficiency baseline. |

## Close read of 2609.14107

- Problem: SDVN control-plane overload from mobility, handovers, dense V2I; multi-controller load imbalance.
- Two deterministic mechanisms:
  - **CCCRM:** offload RSUs from overloaded controllers when a load threshold is exceeded; rank RSUs by minimum session time; scale number offloaded to overload.
  - **DCCRM:** trigger when RTT/QoS degrades; offload most-stressed RSUs to underloaded controllers.
- Evaluation: Mininet-WiFi 2.6 + Ryu/OpenFlow 1.3; 3 controllers, 9 RSUs, 10 vehicles; random-waypoint mobility; threshold `L_th=100/200`.
- Results: lower E2E delay/packet loss; higher load-balancing rate; aggressive threshold wins but too-low thresholds cause excessive RSU reassignment/synchronization overhead.
- No DQN/RL; future work is adaptive thresholds.
- It is **not** identical to our problem: no 15 RSU/250 vehicle abstract simulator, no Jain fairness, no DQN+LSTM, metrics are E2E delay/loss/LBR. But it is the closest recent SDVN control-plane resizing paper and strongly supports the view that lightweight threshold heuristics are the practical baseline.

## What I think

- The scan found **no exact arXiv paper** on DQN+LSTM controller switch migration with our setup. The closest recent work (2609.14107) is **deterministic threshold control-plane resizing in SDVN**, which is essentially our B1/B2/B6 family. That makes our negative result *less* surprising and more defensible: the field’s practical answer is lightweight threshold control, not learned policy.
- This is useful for the thesis: cite 2609.14107 as the closest recent SDVN control-plane resizing comparator and 2504.17046 as the direct switch-migration multi-threshold baseline. It strengthens the reframed “fairness vs migration cost” story.
- It also gives a concrete future-work direction: our Tier-2 RTT gap measurements could connect to their data-plane-centric RTT trigger; but that is future work, not a new experiment before submission.
- Do not claim novelty over 2609.14107; frame our work as a complementary comparative evaluation with an actual learned-policy test and matched-action/observability analysis.
