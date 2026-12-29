---
title: "Opus-5.5 reflection on internet question report"
date: 2026-12-29
tags: [thesis, supervisor, sdvn, regime-map]
model: claude-opus-5-5
reasoning_effort: high
---

# Opus-5.5 reflection on internet question report

# Supervisor notes on the 2026-12-29 exploration

## (1) Is this a defensible thesis direction?

**Yes, conditionally.** "Tuned heuristics beat our DQN/LSTM at utilization 0.74" is not a thesis on its own. Your own Q4 and Q5 sections say this regime is easy and has little headroom, so a reviewer will call the negative result expected. The direction becomes defensible once you show *where the ranking does or does not flip*, especially under high utilization and non-zero blackout cost. Without the stress regime, you have a lab report, not a thesis.

## (2) Strongest framing

**The regime map, with the cost/blackout frontier as its evaluation axis.**

- **Benchmark framing is the weakest.** One simulator and one topology, with no external users, is not a benchmark. Call it a "reproducible evaluation protocol" and treat it as a supporting contribution.
- **The negative result is a finding, not a framing.** It becomes the nominal-regime cell of the map.
- **The bounded positive is not yet earned.** If it appears in the stress regime, the regime map absorbs it naturally.
- **The regime map is robust to how the remaining experiments turn out.** Win or lose under stress, the thesis survives.

Working title: *When does learned switch migration beat budget-aware heuristics in SDVN? A cost-aware regime analysis.*

## (3) Flaws and overclaims

1. **The Q1 table proves almost nothing.** Abstracts never report seeds, CIs, or baseline tuning. A column of "abstract does not show X" is uninformative, and "often appear to compare against untuned" is already an overclaim.
2. **You are vulnerable to your own critique.** You cite Henderson et al. against others. Did B4 and the recurrent policies get a tuning budget comparable to the effort spent tuning B1's budget? If not, "tuned baselines dominate" may really mean "tuned baselines beat untuned RL," which is the same flaw you attribute to the literature.
3. **The Jain headroom argument is wrong in both directions.**
   - Jain is compressed near 1, so 0.96 to 0.99 can correspond to a large drop in max-controller load.
   - Jain = 1 may be infeasible with discrete switches.
   - "At most 0.04" is therefore neither an upper nor a lower bound on meaningful improvement. Only the oracle tells you that.
4. **Q4 cites adjacent work decoratively.** Conditions (i)–(v) are reasonable intuition. The autoscaling and O-RAN abstracts do not establish them. Present them as hypotheses.
5. **The p95 metric is broken.** If p95 saturates at 4.0 ticks, the metric is unusable. "Treat cautiously" is not enough: fix the time resolution or drop the metric.
6. **"No accepted benchmark" rests on one search pass.** Phrase it as "we did not identify one."
7. **The blackout cost model is undefined.** A break-even curve requires stating exactly how blackout enters the metrics: dropped or delayed requests, processing pause, or something else. This is a modeling decision, and the conclusions will hinge on it.
8. **Minor: B1, B2, and B4 are never defined** in the document. Fine internally, fatal in a chapter draft.

## (4) Single next task

**Run the stress sweep: utilization × blackout duration.**

- Utilization: approx. {0.74, 0.85, 0.95}.
- Blackout: {0, 10, 32, 100} ms.
- Policies: B1 budget-2, B2, B4.
- Learned policies get an explicit, documented tuning budget.
- Use ≥5 training seeds with bootstrap CIs.
- Report max-controller load, overload duration, migration count, and blackout exposure, not just Jain.

This one experiment decides the framing: whether a bounded positive exists, and where the frontier bends. Do the oracle/ILP afterwards, only for the cells that matter.

## (5) What to stop doing

- **Stop trying to prove the published DRL papers wrong.** Drop the 5–8 paper full-text audit from the critical path. Show the effect *internally* instead: your learned policy vs. an untuned and a tuned B1. If it beats the first and loses to the second, you have demonstrated the pitfall directly. That evidence is stronger, cheaper, and needs no claims about other authors.
- **Stop adding features to B4** (time/phase, etc.) hoping for a win. That is forking-paths territory. Freeze the learned architectures and vary the regime instead.
- **Stop leading with Jain.** Make it a secondary metric.
- **Stop broad adjacent-field literature passes** (autoscaling, ABR, O-RAN) until the stress results are in.
- **Stop "benchmark" packaging work** until the results justify it.
