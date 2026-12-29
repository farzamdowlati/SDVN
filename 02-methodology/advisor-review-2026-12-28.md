# Advisor review of progress report — project reflection

**Date:** 2026-12-28  
**Reviewer model:** `claude-sonnet-5-5`, reasoning effort `high`  
**Full response:** stored in Obsidian at `Investigations/2026-12-28-advisor-review-of-progress-report.md` (response was truncated at the 8,000-token cap; not resent).

## Verdict from the review

The simulator is well instrumented and the debugging trail is honest, but the current results are not yet a supported thesis result. The strongest headline ("B4 matches B1 with 11× fewer migrations") is not yet valid because the baselines are weak/untuned, the regime is underloaded, the learned agents are undertrained, and the statistics have leakage/forking-path problems. B5, the approved architecture, has no positive evidence yet.

## Main corrections

1. **Baselines are weak.** B1 migrates 58.7 times; B3 random also matches it on Jain (0.991 vs 0.992). B2 makes only 0.7 migrations and is mistuned. Need a tuned heuristic with hysteresis/cooldown or a migration budget.
2. **Migration cost is not an independent metric.** Cost/migration is nearly constant (~4.2), so it is effectively a relabeling of migration count. Do not count it as a second win.
3. **The blackout headline is overstated.** B2 beats all learned policies under blackout (Jain 0.840 vs B4 0.810, p95 2.00 vs 2.47). Blackout was added after agents lost to B1, so it looks post-hoc. It must be a swept sensitivity, not a single-point headline, and needs all baselines, SDs, and training-with/without-blackout.
4. **Statistics are not yet adequate.** 30 rows are 10 agents × 3 eval seeds; effective n is about 10. No CIs or paired tests. Eval seeds 0–2 overlap training seeds 0–9, which is a leakage risk. Same seeds were reused across fixes/reverts (forking paths).
5. **Training is too short.** 10 episodes × 200 ticks = ~2,000 transitions; no-op collapse was observed at this budget. Need learning curves, more training, and diagnostics for recurrence/context claims.
6. **Lead time near zero is ambiguous.** It may mean no proactive behavior, a broken metric, or an unpredictable environment. Need forecast-vs-persistence diagnostics and an oracle-forecast ablation.
7. **Information asymmetry is structural.** B1 sees full state; learned agents see summaries. Action slots change switch identity with load ranking, so the agent may not know what it is moving. One null candidate-context test does not resolve this.
8. **Metrics need reform.** p95 is quantized in 1-tick steps; Jain is saturated; mobility metrics were built but not put in the report; re-migration/ping-pong should be reported directly.
9. **Regime is underloaded and must be stated.** Verified locally: at 100 vehicles and `mu=45`, total load/utilization is `0.302`, max controller utilization `0.604`. This explains why random/greedy can both reach high Jain. Need a utilization-around-70–90% primary regime and held-out regimes.
10. **Action space fixed at 3 controllers.** Do not claim distributed scalability beyond that scope.

## Claims to drop or narrow

- Drop "recurrence is not justified" — say only "no benefit observed at this training budget."
- Drop novelty claims until full-text checks are complete.
- Narrow "11× fewer migrations" to "versus an untuned greedy baseline" until a tuned Pareto baseline exists.
- Narrow "learned policies beat B1 under blackout" to include that B2 beats the learned policies.
- Never present absolute latency values.
- Do not make a positive or negative claim about B5 yet.

## Revised immediate order (advisor-guided)

1. **Audit evaluation protocol:** seed disjointness, utilization, lead-time and cost definitions; add CIs and paired tests.
2. **Training diagnostics:** learning curves, longer training, oracle forecast, forecast vs persistence.
3. **Tuned heuristic baseline:** hysteresis/cooldown/migration-budget baseline; compare against the Pareto frontier.
4. **Choose a defensible primary regime:** utilization around 70–90%, with held-out density/service-rate regimes.
5. **Blackout sweep:** bounded sensitivity range, all B0–B5/R1, report spread; no single-point headline.
6. **Then literature full-text checks, B6 Marwein, SUMO traces, Tier-2 Mininet-WiFi/Ryu.**

## What remains genuinely promising

- B4 reaches Jain 0.969 with ~5 migrations while B2 reaches 0.840 with <1; if that survives a tuned baseline and full training, it is a real "learn when to move" effect.
- A blackout sensitivity curve could become the actual contribution if it shows where avoiding migration beats reacting.
- Determinism, masks, response timestamps, documented reverts, and mobility metrics are good assets.
