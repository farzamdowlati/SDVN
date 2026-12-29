# Opus-5.5 supervisor decision — real-map evaluation

**Date:** 2026-12-28  
**Model:** `claude-opus-5-5`, reasoning effort `high`  
**Full response:** `~/Documents/Obsidian/Hermes/Hermes/Investigations/2026-12-28-opus-real-map-response.md`

## Decision

**Do not move to the real map yet.** Finish the synthetic diagnostics first:

1. Tuned baseline sweep: threshold × hysteresis × migration budget.
2. Training-budget sweep.
3. Report as a **balance-vs-migrations Pareto frontier**, not single numbers.

The real map is a **held-out generalization test**, not the next primary experiment. It adds confounders (trace noise, RSU placement, few independent traces) and will not fix the gap against a properly tuned threshold/hysteresis/migration-budget baseline.

## Corrections to the real-map report

- Separate **load** from **map heterogeneity/correlation**. Load is set by μ and demand scaling; the map contributes spatial heterogeneity and temporal correlation.
- The agent currently sees only controller-level summaries with no time-of-day, per-RSU, or route features. Say plainly that without time/phase features it cannot exploit traffic-light or route structure.
- "B0 gets worse" is not guaranteed. A geography-aware static partition can be good; B0 degrades only if hotspots move across controller domains. Measure that.
- Treat the predicted directions as hypotheses and attach falsification criteria.
- Only the 2026 SDN/Mininet-WiFi paper is directly relevant to the contribution; the other mobility-paper citations justify dataset choice.

## Minimal realism to add to the synthetic simulator first

One factor at a time:

1. **Moving, time-varying hotspots.** This is the key factor separating adaptive/predictive policies from a tuned static threshold.
2. **Platoon-correlated handover bursts.** Stress migration cost and re-migration.
3. Skip variable speed for now; it mostly appears through factor 2.
4. Do not add more RSUs/controllers yet; it changes the action space and breaks comparability.

Also add time/phase features to the observation, or the agent is blind to temporal structure by construction.

## Real-map protocol (later)

- Role: held-out generalization test.
- First real-map study: 3 controllers, 15 RSUs; pick a LuST sub-area/time window with ~250 concurrent vehicles; place RSUs at real intersections; 3 domains; keep the action space identical.
- Primary regime: fix μ and sweep demand (SUMO `--scale`), utilization on x-axis from ~0.3 to 1.0; pre-register one primary cell around 0.75.
- Validate the map before comparing: handover burstiness (Fano factor/index of dispersion), load autocorrelation, cross-domain hotspot movement for ring vs real map. If the map is not measurably burstier/less stationary, the comparison is uninformative.
- Independence: one trace is not multiple seeds. Use disjoint time windows/days and SUMO demand perturbation; report CIs.
- Metrics: overload duration, max-controller-load distribution, migrations, re-migrations within W, blackout exposure in vehicle-ticks, Jain. Forecast skill: LSTM vs persistence. Drop p95 as headline until quantization fixed.

## Order of work

1. Tuned baselines and budget sweep on synthetic map.
2. Synthetic ablations (moving hotspots, platoon-correlated handovers, time/phase features).
3. One real-map window, held out.
4. Tier-2 blackout calibration (minimal Ryu/Mininet-WiFi).

Return to real map only after Pareto frontiers from step 1 exist.
