# Why B6 beat B4 — Marwein analysis and proposed reframing

**Date:** 2026-12-31  
**Question:** why did B4 lose to the “Marwein” B6 baseline, and can the thesis still give a decent answer?

## 1. What the actual Marwein paper does

Marwein et al., *Computer Networks* 254:110805 (2024) is **not** controller switch migration and not DQN:
- Hierarchical SDN-IoV: local SDN controller (LSDNC) at RSU/fog + main controller (MSDNC).
- Selects RSUs for OBU vertical handover using SINR/bandwidth and 0-1 programming.
- MATLAB simulation; metrics HSR, OSR, throughput, delay; ML is future work.

B6 is therefore a **labeled policy-logic adaptation**, not a replication: queue-triggered migration, top-3 candidate RSUs, choose the move minimizing max controller offered load. It uses exact per-RSU `_rsu_load_est`, which is hidden from B4's controller-aggregate observation.

## 2. Why B6 beats B4

- **Privileged per-RSU load + analytic min-max choice.** B6 does not learn; it directly evaluates each candidate migration with exact per-RSU offered load. B4 only sees controller aggregates and must learn the mapping.
- **B4 over-migrates/thrashes.** LuST 08:00: B6 `0.912` Jain / `2` migrations; B4 `0.801` / `22.2`; B1 `0.944` / `9`.
- **Gate is not the cause.** Removing B6's queue gate **improves** it to `0.936` Jain with only `3` migrations. Sonnet's gate/restraint hypothesis was tested and rejected.
- **Reward sign is correct:** higher Jain gives higher (less negative) reward; unit check passed.
- **Observability alone is not enough:** B4 with top-3 RSU load features got `0.792`; BC improves from `0.914` to `0.930` with loads, both below B1 `0.944`.
- **Action space alone is not enough:** B4 full action set got `0.780`; B1 full `0.986`.
- Remaining honest conclusion: the B6 adaptation is a strong model-based heuristic; the evaluated B4 configuration has a policy/optimization problem and over-migrates; exact cause not fully isolated, but gate information is ruled out.

## 3. Is this a fair “Marwein” comparison?

No, not as a replication or equal-information contest. It is fair only as:
> “a Marwein-inspired, load-aware, gated heuristic baseline with privileged per-RSU load information.”

## 4. Proposed reframing (suggestion, not yet adopted)

**Title:** *Migration-Efficient Load Balancing in Vehicular SDN: Fairness vs. Migration Cost on LuST*

**Problem statement:** maximize control-plane Jain fairness across controllers while minimizing switch migrations and preserving served demand.

**Contributions**
1. Labeled adaptation of Marwein's hierarchical handover/RSU-selection formulation to switch-controller migration (not a replication).
2. Benchmark B1 / B6-adaptation / B4 on fairness, migrations, and fairness-per-migration (Pareto view), with the gate-removal ablation.
3. Honest diagnosis: B6's advantage comes from analytic min-max on per-RSU load and low migration churn; B4 over-migrates; observability/action-space/RL ablations bound the claim.

**Decent answer:** yes—ours is a negative/comparative result plus an information-and-migration-efficiency analysis, not a claim about Marwein's original algorithm. Safe sentence:
> “A load-aware Marwein-inspired heuristic outperformed the evaluated DQN configuration while migrating far less; the gap is consistent with exact per-RSU load information and analytic migration choice, and does not establish that DQN is unsuitable.”

## 5. What not to say

- “We reproduced/lost to Marwein” (we adapted, not replicated).
- “DQN cannot solve migration.”
- “B6 cheated” or “the gate explains it.”
- “B6 is an equal-information baseline.”

## Artifacts

- `agents/b6_gate_ablation.py`
- `realmap/data/b6_gate_ablation.json` (B6 `0.912/2`; B6-no-gate `0.936/3`; B4 `0.801/22`; reward sign check passed)
