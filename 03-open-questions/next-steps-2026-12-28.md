# Thesis next steps — execution order

> Evidence review completed on 2026-12-28. This is the working execution plan, not a change to the approved proposal.

## Bottom line

Do not start DQN/LSTM training yet. First reconcile the approved research contract with the working RQs, then repair and calibrate the Tier-1 environment and metric implementation. Training on the current environment would produce results that cannot support the thesis claims.

## Current verified state

- Repository: clean, `main` aligned with `origin/main` at commit `9fe6d1f`.
- Approved title: **Load-Balancing in Distributed SDVN controllers with DQN+LSTM**.
- Approved implementation names Python, Mininet-WiFi, and Ryu; Marwein et al. 2024 is the named comparison target.
- Current Tier-1 environment: seeded NumPy tick simulator with mobility, queues, handover bursts, migration, cooldown, observations, and basic metrics.
- Implemented baselines: B0 static, B1 greedy, B2 threshold, B3 random.
- Verified smoke run: B0–B3 execute successfully over 3 seeds and 3600 ticks.
- Missing: B4/B5/B6, training loop, replay, checkpoints, evaluation harness, scenario matrix, statistical reporting, trace ingestion, and Mininet-WiFi/Ryu validation.

## Non-negotiable scope boundaries

1. The balanced object is the **switch/RSU-to-controller control relationship**. Controller placement, controller scaling, and data-plane traffic engineering remain adjacent work, not the primary action space.
2. Vehicle handover is an input disturbance/traffic event. Controller migration is the agent action. They must never be counted as the same event.
3. The primary claim is the approved SDVN control-plane load-balancing problem. The recurrent encoder and generalization experiments are internal comparisons unless the supervisor explicitly approves an amendment.
4. The primary action space remains discrete switch migration. Fractional/time-sharing migration is an optional ablation.
5. Tier 1 is for training and controlled experiments; Tier 2 Mininet-WiFi + Ryu is required validation, not a replacement for the approved emulation deliverable.

## Phase 1 — freeze proposal-to-experiment traceability

Create a matrix mapping every approved RQ and hypothesis to: experiment, baseline, metric, scenario, and expected result table. Preserve approved RQ1–RQ3 as the top-level questions; label current RQ1–RQ4 as operational subquestions/ablations unless approved otherwise. Explicitly name Marwein in the RQ2 mapping and make dynamic/real-time behavior explicit in RQ3.

Write a one-page scope adjudication covering:

- balanced object and excluded placement problem;
- vehicle handover versus controller migration;
- official title versus working descriptive title;
- approved LSTM-predicts-then-DQN pipeline versus recurrent-DQN internal comparison;
- highway/urban scenario choice;
- Tier-1 simulation versus Tier-2 emulation status.

Update the stale supervisor question about RQ0: O1 is the adopted default unless the supervisor objects. Send the supervisor a short endorsement/objection message rather than reopening settled design choices.

**Exit criterion:** the traceability matrix and scope memo identify one experiment and one metric contract for every approved RQ/hypothesis, with no unnamed mandatory baseline.

## Phase 2 — repair the Tier-1 environment before learning

Fix these implementation blockers:

1. Stable action IDs: define the full nominal action mapping once; use an action mask instead of dynamically renumbering legal actions.
2. Correct `service_rate` observation to expose the configured service rate, not a queue-derived value.
3. Implement configurable overload persistence `tau`.
4. Track request arrival and completion timestamps and calculate actual response-time p95; do not call post-service queue length “packet-in response latency”.
5. Track integer handovers, handover-induced migrations, overload lead time, transient handover-storm imbalance, and re-migration under the declared `2T` rule.
6. Accumulate actual step rewards; remove the `reward_sum` placeholder in `run_baselines.py` and regenerate the smoke artifact.
7. Audit queue/service/drop accounting and calibrate a regime where imbalance—not universal saturation—drives performance differences.

Add automated tests for reset determinism, action mapping/masks, cooldown, migration ownership, overload onset persistence, queue overflow, handover counting, response-time calculation, and metric aggregation.

**Exit criterion:** repeated seeded runs are reproducible; latency is not a constant artifact; no-migration and cost-aware balancing policies differ for the intended reason; all reported metrics have an explicit implementation and unit.

## Phase 3 — make scenarios reproducible

Define a versioned scenario schema at 1 Hz. Support the synthetic ring-road scenario as an explicitly named test scenario and add SUMO/FLOWS trace ingestion only after the schema is fixed. Create a scenario matrix over controller count, vehicle density, speed/mobility pattern, handover rate, and telemetry dropout. Serialize config, code revision, seed, raw per-seed metrics, and trajectory/trace identifiers.

**Exit criterion:** running the same manifest twice produces identical trajectories and metrics within a declared floating-point tolerance; every matrix cell is present or fails loudly.

## Phase 4 — implement the mandatory comparison set

Implement in this order:

- B4: memoryless/stacked-frame DQN;
- B5: the approved LSTM-predict-then-DQN pipeline;
- recurrent-DQN/LSTM encoder as the internal architecture comparison;
- B6: Marwein-style hierarchical/policy-logic reproduction, clearly labeled as an analytical/policy comparison if it cannot share the same simulator.

Use training/evaluation separation, sequence-aware replay for recurrent agents, fixed evaluation seeds, checkpoints, and complete configuration capture. Include Double/Dueling switches only when the base agent is reproducible.

**Exit criterion:** short sanity/overfit tests pass, checkpoints reload, and B4/B5/architecture variants run on identical scenarios and seeds alongside B0–B3 and B6.

## Phase 5 — statistical experiment matrix

Primary outcomes: Jain fairness over the declared controller-load signal and actual p95 control-plane response latency. Guard rails: overload events/ticks, packet loss, migrations per slot, migration cost, re-migration rate, convergence/stabilization time. Mobility outcomes: handover rate, handover-induced migration rate, transient imbalance during handover storms, and proactive lead time.

Report raw per-seed values, means, dispersion/confidence intervals, paired comparisons, and the exact scalar reward weights/normalization. Retain approved E_lb, QoS, and controller-efficiency values for proposal traceability, but do not use E_lb alone because it can be negative and can reward poor absolute performance.

**Exit criterion:** a manifest-driven matrix covers density × controller count × mobility × agent variant × observability masking, with no missing cells and a machine-readable result table.

## Phase 6 — literature hardening

Before freezing the novelty wording, full-text verify the strongest recent competitors: the 2026 vehicular MARL paper, 2025 DDPG IoV placement, 2025 BiLSTM distributed-SDN balancing, GRU/controller-load prediction, CLB-LP, fuzzy-LSTM joint balancing, BSM-LP, MOOO-RDQN, Temporal Deep Q, and multi-area SDVN control-plane papers. Resolve whether the vehicular MARL paper performs control-plane switch migration, controller placement/selection, or another-layer balancing.

Then update the stale v2 gap in `01-literature/literature-map.md`, reconcile `04-literature-review/50-synthesis.md` and `60-meta-analysis-2026-09.md`, complete load-bearing BibTeX metadata, and distinguish full-text, abstract-only, search-snippet, and corpus-term-scan evidence labels.

Use the defensible gap wording: recurrent learned controller policy for switch/controller association in a distributed SDVN control plane, under explicit mobility and partial local observability, with migration cost and stability reported alongside balance and latency. Avoid absolute “first ever” claims.

**Exit criterion:** each nearest competitor has a primary-source classification and explicit contrast; the gap statement is version-consistent across the review.

## Phase 7 — Tier-2 validation

Build a non-interactive 3-controller/15-RSU Mininet-WiFi + Ryu runner. Port the shared configuration and one trained policy, replay one controlled mobility/load scenario, collect the same core metrics, and produce a simulation-versus-emulation result table with exact topology, seed, checkpoint, and commands.

**Exit criterion:** Tier 2 runs without manual edits and shows whether the direction of the Tier-1 result is preserved, with magnitude differences explained.

## Immediate next work block

1. Create the proposal-to-experiment traceability matrix and scope adjudication.
2. Repair the action contract, reward accumulation, service-rate field, latency metric, handover count, and overload persistence.
3. Add tests and regenerate the baseline smoke artifact.
4. Only then begin B4/B5 implementation.
