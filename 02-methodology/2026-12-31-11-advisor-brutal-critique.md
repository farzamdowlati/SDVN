# Brutal advisor critique — Sonnet-5.5 & GPT-6.2-Sol

**Date:** 2026-12-31

Both advisors scored the project **5/10**. Consensus: defensible only as a bounded negative result; current framing overreaches; Tier-1/blackout/Tier-2 need tighter scope.

## Sonnet-5.5

### Thesis defensibility
Yes, but only as a bounded negative result. The original DQN+LSTM hypothesis is refuted; anything stronger is unsupported.

### Fatal flaws
- The blackout axis is inert. B1 Jain is constant across 0–1000 ms; a “cost-aware regime map” on an insensitive axis is mostly empty.
- Real-map evidence is one 175 s trace; five seeds are training seeds, not scenario variance.
- No explanation of why B4 loses; could be implementation/reward/action-space failure.
- Cost model (5 ticks, 0.5 service) is uncalibrated.

### Overclaims / invalid claims
- “Regime map” is invalid if no regime boundary is shown. B1 wins everywhere: dominance result, not a map.
- Any claim that Tier-2 validates migration is invalid. 22/22 controller changes is plumbing, not load-balancing fidelity.
- 15.7 ms vs 20.2/24.5 ms at a 10 ms probe is noise-level; n tiny.
- 2-AP/2-station pilot n=5 with hacks is not representative of RSUs (Wi-Fi APs are not DSRC/C-V2X).
- Do not generalize B1 beyond budget-2; check whether budget was tuned on test data and whether B4 had equal tuning effort.

### Weakest experiment
Tier-2 timing (6 re-pointings, 10 ms probe, no variance/load/link to traces). Runner-up: stress grid, since B1 is flat.

### Cut
Tier-2 handover narrative to appendix; B5/R1 null results unless framed as ablations; Pareto/transfer claims unless WP5 completes; any hardware/testbed-validation language.

### Must run before defense
- ≥10 held-out LuST windows with paired bootstrap on the real map.
- B1 budget sweep (1,2,3…) and equal-effort B4 tuning.
- Behavior-cloning/imitation-of-B1 upper bound and reward/action-space ablation to diagnose B4 failure.
- Blackout sensitivity check with a metric that responds; if none, drop the blackout claim.
- Tier-2 repeats n≥20 with ≤1 ms probe and statistical test; calibrate blackout parameters to measured gaps.
- WP5 full matrix with seed-variance table.

### Exact defensible framing
“In a migration-cost-aware SDVN simulator, a budgeted threshold heuristic (B1) outperforms DQN+LSTM on load balance (Jain) in synthetic and one held-out LuST trace. Learned policies gave no demonstrated advantage under the tested costs, and the blackout parameter did not discriminate policies by Jain. A scope-limited Mininet-WiFi/Ryu pilot shows the migration schedule is executable on an OpenFlow control plane with millisecond-scale reply gaps. No claims are made on real-network fidelity, queueing, or blackout impact.”

### Score
**5/10** — honest/passable negative result; thin on diagnosis, scenario diversity, calibrated cost. Multi-trace evaluation + failure diagnosis could reach 6.5–7.

## GPT-6.2-Sol

### Thesis defensibility
No, as submitted. Bounded negative result is defensible, but the cost-aware regime map lacks a completed cost–performance comparison.

### Fatal flaws
- Jain fairness can improve while queues grow or throughput falls; need service and migration-cost accounting to rank policies operationally.
- Blackout model uncalibrated; 5 ticks/half service is assumption, not consequence.
- One 175 s LuST window is one workload realization; 5 seeds/50 episodes do not establish workload generalization.

### Overclaims
- B1’s invariant .965 reflects blackout-blind evaluation, not resilience; same service penalties must be applied before comparing blackout sensitivity.
- B4 loses in paired bootstrap under tested conditions; does not prove RL cannot help or equivalence across blackout/workloads.
- 22/22 replay verifies execution of scheduled controller changes, not online policy effectiveness; probe gaps do not isolate controller outage or calibrate service loss.

### Weakest experiment
LuST validation: one window; repeated training/eval cannot show ranking survives different demand patterns.

### Cut
Cut DQN+LSTM novelty pitch and Tier-2 performance-validation language; move B5/R1 null variants and handover debugging to appendix; drop exhaustive WP5 matrix if necessary, finish focused comparison.

### Must run
- Compare B1/B2/B6/B4 on paired synthetic workloads and multiple nonoverlapping held-out LuST windows; match information, cadence, feasible actions, migration budgets, cost accounting.
- Report Jain, served demand, tail queue/delay, migration count; sweep budget and blackout assumptions; show nondominated points; call it simulator sensitivity, not deployment calibration.
- Matched DQN-without-LSTM ablation if retaining recurrence claim; audit bootstrap units: preserve pairing, separate workload variation from training-seed variation, don’t resample ticks.
- Tier-2 is not performance validation.

### Exact defensible framing
“This thesis benchmarks controller reassignment policies for SDVN load balancing. Under the tested simulator settings and LuST window, DQN+LSTM did not outperform the strongest heuristic on Jain fairness. The emulator verified execution of scheduled controller reassignments; it did not validate simulated queue dynamics or blackout costs.”

### Score
**5/10** — useful negative comparison; incomplete cost analysis and weak external validity.
