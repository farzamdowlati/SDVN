# Proposal-to-experiment traceability matrix

**Status:** working contract for implementation; preserves the approved proposal v05 rather than amending it.

## Scope contract

- Official title: **Load-Balancing in Distributed SDVN controllers with DQN+LSTM**.
- Primary problem: control-plane load imbalance across distributed SDVN controllers.
- Primary actuator: migrate an RSU/switch's controller association; controller placement and controller scaling are excluded from the primary action space.
- Vehicle handover is an environmental disturbance and measurement; controller migration is an agent action.
- Committed architecture: LSTM load forecaster → DQN decision policy, matching the approved proposal's method wording.
- Internal architecture comparison: recurrent-DQN/LSTM state encoder and stacked-window/memoryless DQN. These test the architecture question without replacing the approved primary claim.
- Tier 1: seeded abstract NumPy environment for training and controlled experiments.
- Tier 2: Mininet-WiFi + Ryu validation of one trained policy under a controlled mobility/load scenario.
- Mandatory named comparison: Marwein et al. (2024), implemented as a clearly labeled Marwein-style hierarchical/policy-logic comparison because the published evaluation is analytical/MATLAB rather than an OpenFlow artifact.

## Approved RQs mapped to experiments

| Approved RQ | Operational question | Experiment(s) | Required comparisons | Primary outcomes | Guard rails / outputs |
|---|---|---|---|---|---|
| RQ1: how to combine DQN+LSTM for vehicular load balancing? | Does the approved LSTM-forecast → DQN-act pipeline form a reproducible control-plane load-balancing policy under explicit mobility? | E1 architecture and environment validation; E2 pipeline training/evaluation | B0 static, B1 greedy, B2 threshold, B3 random; pipeline agent | Jain fairness over controller load; actual p95 control-plane response latency | overload events, packet loss, migration count/cost, re-migration, handover rate; complete config and seed manifest |
| RQ2: how much improvement versus Marwein and which parameters matter? | What is the improvement over the named Marwein reference, and how do architecture/time-step/learning parameters affect it? | E3 named-baseline comparison; E4 architecture ablation; E5 parameter sensitivity | Marwein-style B6; B4 stacked-window DQN; approved pipeline; recurrent-DQN encoder | paired differences in fairness and p95 latency; parameter-response curves | migration cost, stability, confidence intervals, fixed reward normalization/weights |
| RQ3: behavior in real-time/dynamic traffic | Does the policy remain stable and useful as density, speed, handover rate, and observability change? | E6 scenario matrix; E7 proactive response; E8 Tier-2 fidelity validation | threshold and cost-aware classical policies; trained variants | scenario-wise fairness, p95 latency, overload lead time | transient handover-storm imbalance, handover-induced migration rate, packet loss, re-migration, simulation-vs-emulation direction |

## Operational subquestions and hypotheses

These are implementation-level questions, not replacements for the approved RQs.

| Operational item | Parent approved item | Test | Evidence required |
|---|---|---|---|
| Q1: What characterizes imbalance under mobility? | RQ1/RQ3 | Relate zone crossings, handover rate, density, and controller load skew across controlled scenarios. | Per-seed scenario metrics and traces; no causal claim from correlation alone. |
| Q2: Does recurrent policy memory add value? | RQ2 | Compare stacked-window DQN, approved forecast-then-act pipeline, and recurrent-DQN encoder on identical seeds. | Paired results and ablation table. |
| Q3: What is the balance–migration-cost trade-off? | RQ2/RQ3 | Report the Pareto relationship between fairness/latency and migration count/cost/re-migration. | Normalized fixed reward plus independent guard-rail metrics. |
| Q4: Does transfer work across regimes? | RQ3 | Train on one declared regime and evaluate on held-out density/controller/mobility regimes without full retraining. | Held-out manifest and degradation table; internal generalization result, not an approved new RQ. |

## Approved hypotheses mapped to falsifiable tests

| Approved hypothesis | Falsifiable prediction | Test |
|---|---|---|
| H1: DQN+LSTM reduces switch handover versus heuristic schemes. | Under the thesis's terminology, the learned policy reduces **controller reassignment/migration churn** relative to heuristics at matched overload/latency targets; vehicle handover remains a separate disturbance metric. | Compare migration count, re-migration rate, fairness, and p95 latency against B1/B2/B6 on identical seeds. If only churn falls by sacrificing latency or overload, H1 is not supported. |
| H2: adaptive scheme improves balance and capacity. | The learned policy improves Jain fairness and/or reduces actual p95 response latency and overload/packet loss without unacceptable migration cost. | Paired comparison with B0–B3/B6, with confidence intervals and guard rails. |
| H3: learning rate and LSTM time steps materially affect performance. | Declared changes to learning rate and sequence length produce measurable differences in primary outcomes under the same scenario/seed protocol. | Pre-registered sensitivity grid; report effect sizes, not only the best run. |
| H4: stable under dynamic/high traffic. | Performance remains bounded and migration churn does not explode as density, speed, handover rate, and demand are increased. | Held-out high-dynamics scenarios with overload, packet loss, re-migration, and lead-time reporting. |

## Metric contract

- Primary balance metric: Jain fairness over the declared controller-load signal.
- Proposal traceability metrics: `E_lb`, `QoS`, and controller efficiency `eta_ctrl`, with definitions and normalization shown.
- Primary latency metric: actual p95 control-plane request response time derived from arrival/completion timestamps.
- Guard rails: overload events/ticks, packet-loss rate, migrations per slot, migration cost, re-migration within the declared `2T` window, and stabilization time.
- Mobility metrics: vehicle handover count/rate, handover-induced migration rate, transient handover-storm imbalance, and proactive lead time before overload.

No result is interpreted from a single fairness number. `E_lb = 1 − CV` is retained because it is proposal-committed, but Jain fairness and absolute latency/overload outcomes are required because `E_lb` can be negative and can hide poor absolute performance.

## Completion rule

A research question is not considered answered until its experiment has: fixed configuration, at least the named comparisons, multiple declared seeds, raw per-seed metrics, aggregate uncertainty, and a result table that distinguishes vehicle handover from controller migration.
