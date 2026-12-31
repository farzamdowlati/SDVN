# Thesis reframe — outline and draft results/claims

**Date:** 2026-12-31  
**Working title:** *Evaluating Switch-Migration Policies for Load Balancing in Software-Defined Vehicular Networks*  
**Status:** writing draft; no new experiments.

## Abstract (draft)

Control-plane load imbalance in distributed software-defined vehicular networks (SDVNs) is often addressed by migrating RSU/switch-controller associations. This thesis evaluates whether learned migration policies outperform simple classical rules under reproducible simulation and a control-plane emulation check. We build a tick-level SDVN simulator with explicit migration cost and blackout parameters, three tiers of evaluation (synthetic scenarios, SUMO-derived LuST and InTAS traces, and a Mininet-WiFi/Ryu testbed), and an accounting contract that reconciles offered, served, dropped, and queued requests. Across synthetic and real-map settings, a greedy migration heuristic is a strong baseline: on the primary LuST window it reaches Jain fairness 0.944 with top-3 candidate actions and 0.986 with the full RSU action set, whereas the evaluated DQN policy reaches 0.837 and 0.780 respectively. Behavior-cloning and matched-action diagnostics show that the learned policy does not exploit the available action space; the cause of its shortfall is not fully isolated. A Mininet-WiFi/Ryu pilot verifies that a 22-event migration schedule can be executed on an OpenFlow control plane (22/22 controller changes; 15.7 ms mean reply gap), but does not reproduce the simulator's queue/fairness metrics. The defensible result is a bounded negative/comparative finding: in the tested configurations, the evaluated learned policies show no demonstrated advantage over greedy migration; action-space design and policy/training limitations remain open.

## Chapter outline

1. **Introduction**
   - SDVN control-plane load imbalance; switch/RSU migration as actuator.
   - Research questions: RQ1 imbalance characterization; RQ2 learned vs classical policies; RQ3 cost/latency trade-off; RQ4 transfer/generalization.
   - Contributions: reproducible three-tier evaluation; accounting contract; negative/comparative result; action-space audit; feasibility-only Tier-2.
   - Explicit scope: controller placement/scaling excluded; vehicle handover is disturbance.
2. **Background and Related Work**
   - SDN/SDVN control plane; switch migration; load-balancing metrics (Jain, queue, served demand).
   - DQN, recurrent/LSTM policies, action masking; Marwein-style hierarchical policy logic as labeled comparison.
   - Evaluation gaps: uncalibrated migration blackout, single-window traces, action-space mismatch.
3. **Methodology**
   - Tier-1 tick simulator; state/action/reward; B0–B6 definitions.
   - Accounting contract (`offered = served + dropped + queued`).
   - Trace pipeline: SUMO LuST/InTAS extraction, 15 RSUs, 3 controllers, hysteresis.
   - Tier-2: Mininet-WiFi + Ryu + OVS; `roam_switch`; controller re-pointing; timing probes.
4. **Experimental Setup**
   - Primary synthetic regime; stress grid; real-map windows; seed protocols.
   - Action-space variants: top-3 candidate vs full RSU set; mask verified in exploration, greedy, target max.
   - Metrics: Jain, queue Jain, served fraction, migrations/cost, overload, blackout exposure.
5. **Results**
   - 5.1 Synthetic Tier-1 (B1 strong; blackout-insensitive Jain).
   - 5.2 Real-map LuST/InTAS (B1 first; B4/B6 below).
   - 5.3 Matched-action experiment (corrected table; decomposition).
   - 5.4 B4 diagnosis (500 ep, obs+loads, BC, restricted-B1, full-action).
   - 5.5 WP5 density × K × mobility matrix (rankings vary; B4/B5 never beat B1).
   - 5.6 Tier-2 and blackout calibration (execution-only; limitation).
6. **Discussion and Threats to Validity**
   - Negative result wording; action-space confound; no causal claim about DQN/LSTM generally.
   - Internal validity: accounting, masks, seed overlap fixed; limited training seeds on newer windows.
   - External validity: two maps, short windows; no retuning for larger action set.
   - Construct validity: Jain alone misleading under blackout; served fraction/queue needed.
   - Tier-2 scope: no queue/Jain fidelity.
7. **Conclusion and Future Work**
   - Bounded answer; future: full-action retuning, longer windows, more scenarios, Tier-2 repetitions, broader WP5.
   - Reproducibility artifact list.

## Draft Results chapter — key tables

### Synthetic primary (250 vehicles, μ=45, util 0.95)

| Policy | Jain 0 ms | Jain 1000 ms |
|---|---:|---:|
| B0 static | 0.794 ± 0.017 | 0.794 ± 0.017 |
| B1 greedy | **0.965 ± 0.005** | **0.965 ± 0.005** |
| B2 threshold | 0.917 ± 0.044 | 0.951 ± 0.005 |
| B4 DQN | 0.905 ± 0.018 | 0.895 ± 0.044 |
| B6 Marwein | 0.960 | 0.963 |

### Real-map windows (Jain mean ± std over eval seeds)

| Policy | LuST 08:00/175 s | LuST 18:00/60 s | LuST Acer 08:00/175 s | InTAS 08:00/175 s |
|---|---:|---:|---:|---:|
| B0 | 0.782 | 0.808 | 0.807 | 0.670 |
| B1 | **0.944 ± 0.005** | **0.939 ± 0.009** | **0.943 ± 0.002** | **0.937 ± 0.005** |
| B2 | 0.884 ± 0.007 | 0.862 ± 0.007 | 0.884 ± 0.010 | 0.816 ± 0.022 |
| B6 | 0.912 ± 0.001 | 0.895 ± 0.002 | 0.912 ± 0.004 | 0.857 ± 0.004 |
| B4 | 0.837 ± 0.038* | 0.922† | — | 0.751† |

`*` 5 train × 5 eval seeds, 50 ep. `†` 1 train seed, 200 ep.

### Matched action space — LuST 08:00/175 s

| Policy | Top-3 action set | Full RSU action set |
|---|---:|---:|
| B1 greedy | 0.9438 ± 0.005 | **0.9858** |
| B4 DQN | 0.8367 ± 0.0378 | 0.7800 ± 0.0469 |
| BC of B1 (current obs) | 0.914 rollout | not run |

Decomposition: B1 action-space cost `0.0420` Jain; B4 changes `-0.0567` with full set; optimization gap within top-3 `0.1071`; within full `0.2058`. BC used top-3 action set.

### WP5 density × K × mobility (Jain; selected cells)

| Cell | B1 | B2 | B4 | B5 | B6 |
|---|---:|---:|---:|---:|---:|
| v150-k3-static | 0.951 | 0.882 | 0.915 | 0.796 | 0.942 |
| v250-k3-static | 0.964 | 0.950 | 0.825 | 0.844 | **0.965** |
| v350-k3-static | 0.952 | **0.960** | 0.806 | 0.879 | 0.959 |
| v350-k5-moving | 0.932 | 0.876 | 0.757 | 0.782 | 0.923 |

B4/B5 never beat B1; B2/B6 edge B1 in two cells. Learned rows are exploratory (1 seed × 10 ep).

### Tier-2 / calibration

- Handover: 5/5 recover; max gap `~0.229 s`.
- 15-AP controller re-point: mean `24.5 ms` vs baseline `20.2 ms`.
- B4 schedule replay: 22/22 controller changes; mean gap `15.7 ms`, max `39.6 ms`.
- Blackout sweep: B1 Jain flat 0.9437–0.9445; B4 served drops only at 1000 ms (`0.713`); report limitation.

## Claims to keep / avoid

**Keep**
- “In the tested configurations, the evaluated DQN/LSTM policies showed no demonstrated advantage over a greedy migration heuristic.”
- “The result is qualified by action-space differences and limited hyperparameter retuning.”
- “Tier-2 verifies migration-schedule execution and timing only.”

**Avoid**
- “DQN+LSTM cannot outperform heuristics.”
- “B1 always wins” (B2/B6 edge it in synthetic matrix cells).
- “Blackout is robustly handled.”
- “Tier-2 validates the simulator's fairness/queue results.”
- “B4's failure cause is proven.”

## Immediate writing tasks

1. Fill exact seed counts/CIs in tables; mark single-seed cells.
2. Write Chapter 5 around the four tables and the diagnosis subsection.
3. Trim claim language in Abstract/Conclusion to the safe wording above.
4. Build BibTeX/threats-to-validity section; then transfer to LaTeX/Overleaf.
