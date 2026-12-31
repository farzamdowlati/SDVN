# Minimum viable path to a defensible thesis — Sonnet-5.5 & GPT-6.2-Sol

**Date:** 2026-12-31

Both agree: a 5/10 is about the claims, not a dead end. The already-supported finding—budgeted heuristics beat DQN+LSTM—can anchor a defensible thesis.

## Shared minimum viable thesis

**Include**
- B0/B1/B2/B6 vs B4 comparison on identical workloads.
- Multi-window non-overlapping LuST evaluation (Sonnet ≥8; Sol ≥3).
- Jain plus a service/queue metric and migration counts.
- One diagnosis of why B4 loses.
- Tier-2 as feasibility/calibration check only.
- Calibrated blackout mapping where possible (Tier-2 gaps 15.7–24.5 ms controller, 0.23 s handover).

**Remove**
- “Learned novelty” / DQN+LSTM superiority pitch.
- Further B5/R1 tuning (one null-result table).
- Full WP5 ablation/Pareto matrix if needed.
- Tier-2 performance-validation language.
- Blackout-robustness claims; report flat sweep as limitation.

## Shared ordered plan (Sol 5-step; merge Sonnet calibration)

1. **Validate metrics/model accounting.** Replay one trace; measure served/offered demand and queue if modeled; counters reconcile; call it served/offered proxy, not throughput.
2. **Lock Tier-1.** Replay B0/B1/B2/B4 on identical workloads; report Jain, service, migrations, paired uncertainty for B4–B1/B4–B2.
3. **LuST sensitivity.** Add preselected non-overlapping 175 s windows (Sol: 2 more; Sonnet: ≥8 if feasible); report each window and exceptions/rank reversals.
4. **Diagnose B4 once.** Ablate LSTM/reward/budget; log moves and pre/post imbalance; if unexplained, state limitation.
5. **Calibrate/limit blackout.** Map measured Tier-2 gaps to ticks; rerun B1/B4 at calibrated ±2×; pass if axis responds or show irrelevance.
6. **Reframe Tier-2.** Show measured gaps feed the simulator cost model; audit recovery counts, verified re-pointings, gap definition; no performance claims.

## Time estimates
- **Sonnet:** ~9–11 weeks (3 weeks steps 1–3, 2 weeks diagnosis, 1–2 WP5, 1 Tier-2, writing parallel).
- **Sol:** ~3 weeks if harness is reusable (optimistic; 1 metrics/Tier-1, 1 LuST/audits, 1 writing/admin).

## Exact titles
- **Sonnet:** *Budgeted Switch Migration for Load Balancing in Software-Defined Vehicular Networks: When Does Learning Help? A Simulation and Testbed Study*
- **Sol:** *Evaluating Switch-Migration Policies for Load Balancing in Software-Defined Vehicular Networks*

## What to tell the supervisor
- “Both reviews converge on the same weaknesses. I’m repositioning from ‘DQN+LSTM novelty’ to an evidence-based comparative study, where the negative result is the contribution.”
- “Please sign off on: dropping the novelty claim, multi-window LuST evaluation, and Tier-2 used for calibration/feasibility only.”
- Use B1-vs-B4 bootstrap and flat stress grid as evidence the reframe is already supported.
- Sol version: “I’m asking you to approve a comparative evaluation, not a new learning algorithm. B4 trails simpler policies in the current tests. Can we agree these five checks are the submission bar and close remaining WP5 scope?”
