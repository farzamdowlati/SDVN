# Internet exploration of Opus-5.5 research questions

**Date:** 2026-12-29  
**Purpose:** explore the seven research questions from Opus-5.5 using free scholarly sources and decide what could defensibly justify the thesis.  
**Evidence level:** OpenAlex metadata and abstracts unless noted; full texts were not read for every cited paper. Treat baseline/timing details as leads for the next pass.

## Short answer

The most defensible thesis framing is **not** “DQN+LSTM beats classical SDVN load balancing.” The evidence supports a narrower, more honest contribution: a **reproducible evaluation showing that tuned classical baselines dominate current learned switch-migration policies in this simulator**, with a **fairness-versus-migration/blackout frontier** and a clearly documented **regime map** of where learning might still help.

## Q1. How strong are the baselines in published learned switch-migration papers?

What the abstracts show:

| Paper | Method | Claimed result | What the abstract does not show |
|---|---|---|---|
| DRL-SMS 2022, DOI `10.1016/j.prime.2022.100038` | DDQN for switch migration | Better balance and reduced balancing time | Baseline names, migration count/cost, seeds/CIs |
| ELB-PDQN 2021, DOI `10.1109/hoticn53262.2021.9680823` | Prioritized DQN, multi-agent placement | “At least 37.6%” improvement over existing schemes | Which schemes, cost, utilization, seeds |
| Online RL 2024, DOI `10.1109/access.2024.3459952` | RL switch migration with flow-arrival/hop cost | Balances load across topologies | Budgeted greedy, statistical uncertainty |
| SAR-LB 2021, DOI `10.3390/electronics10020162` | RL switch/controller selection | Up to 34% better normalized load deviation | Tuned heuristic baseline, blackout cost |
| DRL mapping 2020, DOI `10.1109/access.2020.3043511` | DQN switch-controller mapping | Best stability vs latency-only/load-only optimizations | Migration-count budget, cost frontier |
| FractionalLB 2024, DOI `10.1109/lnet.2024.3357089` | MILP/heuristic fractional migration | Better synchronization cost and min-max load ratio | Learned comparison; seed-level CIs |

**Implication [U]:** our negative result is plausible as a correction: published DRL switch-migration wins often appear to compare against untuned or differently optimized comparisons, and abstracts rarely expose migration-count budgets, utilization regimes, and statistical uncertainty. But this is **not proven** without a full-text baseline table.

## Q2. What does a switch migration actually cost in real controllers?

Evidence already collected in `02-methodology/migration-blackout-literature-2026-12-28.md`:

- **ElastiCon (HotSDN 2013)** established elastic distributed controllers and dynamic switch/controller mapping; migration is a real control-plane operation.
- **BalCon/BalConPlus (JSAC 2019)** treats switch-migration blackout as an adverse effect; BalConPlus is designed to avoid it; the paper reports a Ryu testbed.
- **IEICE 2024** models blackout as a controller processing pause that can violate delay requirements.
- **Naji et al. 2025 survey** defines blackout as a temporary disruption in switch-controller communication that can cause packet loss or delay; it repeats a **32 ms response-time** claim for BalConPlus.
- No downloaded source provides a direct physical-hardware distribution of blackout duration. The 32 ms value is a reported benchmark, not a calibrated blackout distribution.

**Implication [U]:** blackout must be a **sensitivity parameter**, not a fixed unexamined constant. The strongest thesis contribution here is a break-even curve: at what blackout duration does the migration-count advantage of B1 budget-2 outweigh its fairness/overload behavior? Tier-2 Ryu/Mininet-WiFi should measure the actual migration interval.

## Q3. What do real vehicular traces say about load dynamics?

Verified scenario papers:

- **LuST 2015**, DOI `10.1109/vnc.2015.7385539`: 24-hour Luxembourg SUMO mobility scenario for vehicular networking research.
- **InTAS 2022**, DOI `10.52825/scp.v1i.102`: real Ingolstadt road map, buildings, bus stops, 20 real traffic-light programs, activity-based demand, validated at 24 measurement points.
- **MoST 2018**, DOI `10.29007/1zt5`: 3D intermodal urban scenario with heterogeneous vehicle classes and vulnerable road users.
- **Turin 2021**, DOI `10.1109/tmc.2021.3075985`: 600 km² urban SUMO model.
- **T-Drive** taxi GPS dataset exists; more general mobility traces also exist, but no trace statistic for handover Fano factor or hotspot drift speed appears in these abstracts.

**Implication [U]:** real traces justify moving beyond a stationary ring, but the exact burstiness/autocorrelation values are not in the papers I inspected. Before a real-map experiment, we should extract from one scenario: handover Fano factor, controller-load autocorrelation horizon, and hotspot drift speed, and compare these with our synthetic values (base Fano 0.97; platoon Fano 1.30).

## Q4. In which regimes do predictive or learned controllers beat reactive heuristics?

Abstract-level evidence from adjacent systems:

- **O-RAN/5G mobility load balancing 2023**, DOI `10.1109/vtc2023-spring57618.2023.10201091`: Q-learning for MLB in realistic vehicular scenarios.
- **DRL mobility load balancing 2019**, DOI `10.1109/jiot.2019.2935010`: deep RL for ultradense-network load balancing.
- **Burst-aware predictive autoscaling 2020**, DOI `10.1109/tsc.2020.2995937`: explicitly targets bursty workload prediction.
- **Autoscaling under dynamic workloads 2024**, DOI `10.1109/tsc.2024.3354062`: studies adaptive autoscaling under changing workload.
- **Cloud autoscaling ML 2024**, DOI `10.1007/s10723-024-09783-1`: notes static/proactive heuristics fall short under dynamic workloads.

**Implication [U]:** learning/prediction is most likely to help when (i) utilization is near saturation, (ii) load changes faster than the reactive threshold, (iii) bursts/periodicity are predictable, (iv) action effects are delayed, and (v) the action space has meaningful multi-step coupling. Our current regime (utilization ≈0.74) is not obviously in that regime. The fair best-case test should be a **stress regime**: high utilization, delayed actuation/blackout cost, and periodic/moving hotspots. Our moving-hotspot + time-feature ablation is a first step, not a complete best-case test.

## Q5. How much headroom exists above greedy?

Relevant theory and formulations:

- **Elastic Switch Migration 2018**, DOI `10.1109/access.2018.2795576`: switch migration is NP-hard, with heuristic solutions.
- **FractionalLB 2024**, DOI `10.1109/lnet.2024.3357089`: MILP formulation for fractional switch migration; useful basis for an oracle/offline optimum.
- **Online Makespan Scheduling with Job Migration 2021**, DOI `10.1007/s00453-021-00852-5` and **Online Vector Load Balancing with Few Reassignments 2023**, DOI `10.4230/lipics.itcs.2023.65`: online reassignment with limited moves has explicit approximation/recourse tradeoffs.

**Implication [U]:** at our 250v regime, B1 budget-2 already has Jain `0.960`; the maximum possible Jain is `1.000`, so the raw Jain headroom is at most about `0.04`. That is a structural reason why a learned policy is unlikely to show a large win on Jain alone. The larger opportunity may be in **migration count, blackout exposure, and overload duration**, where B1 budget-2 and B2 differ substantially. An ILP or small exhaustive oracle should be run to quantify the real headroom rather than treating Jain=1 as the bound.

## Q6. Evaluation pitfalls for DRL in networking; is Jain the right metric?

- **Henderson et al., Deep RL that Matters**, DOI `10.1609/aaai.v32i1.11694`: nondeterminism, seeds, and hyperparameter tuning materially affect comparisons; point estimates without uncertainty are unsafe.
- **Agarwal et al., rliable / statistical precipice**, DOI `10.48550/arxiv.2108.13264`: use bootstrap confidence intervals and robust aggregate metrics rather than bare means.
- **Real-world ML-for-networking gap:** 2025 “Into the Wild” DOI `10.1145/3766882.3767186` reports that ML-based ABR policies trained in simulation often fail to generalize; 2019 “Learning in situ” DOI `10.48550/arxiv.1906.01113` found sophisticated learned control difficult to outperform simple heuristics in the wild.
- Metrics: Jain’s index compresses near 1 and ignores absolute overload; SDN load-balancing work typically should also report max-controller utilization, overload probability/time, response-time tails (p95/p99), queueing delay, migration count/cost, and re-migration.

**Implication:** adopt training-seed CIs, keep the frozen protocol, report overload duration and max-controller load alongside Jain, and treat p95 cautiously because our current tick model saturates it at 4.0.

## Q7. Is there an accepted open benchmark for SDVN controller load balancing?

Search found no standard, widely adopted open benchmark tailored to SDVN controller load balancing. Existing work is scattered:

- SDVN surveys and open-issue papers: `10.1109/access.2020.3042717` (Software-Defined Vehicular Networking: Opportunities and Challenges), `10.1109/access.2024.3355313` (SDN-Based VANET Routing survey).
- Open-source controller comparisons exist, but they evaluate controllers, not SDVN switch-migration policies.
- Adjacent simulation platforms exist (SUMO/Mininet-WiFi/Veins-style setups), but no common protocol for baselines, seeds, blackout, cost, and utilization was identified in this pass.

**Implication [U]:** a benchmark/reproducibility contribution is plausible—our simulator, frozen protocol, tuned baselines, negative results, and blackout sensitivity sweep could be packaged as a small reproducible benchmark. The risk is that a benchmark/negative-result thesis may be judged as less novel than a positive algorithm; the advisor should decide whether this is an acceptable master’s contribution and what venue/framing fits.

## Overall synthesis for the thesis

What can be defended now:

1. **Benchmark/negative result:** In a reproducible SDVN simulator at a utilization-valid regime, tuned classical baselines dominate current DQN/LSTM/recurrent policies; naive comparisons against untuned baselines are misleading.
2. **Cost-aware frontier:** balance versus migrations/blackout is the most meaningful axis; Jain alone has little headroom.
3. **Regime map:** moving hotspots and platoon bursts change the ranking; time/phase features help B4 but not enough; high-utilization/blackout stress regimes are the remaining test.

What cannot be claimed yet:

- That published DRL switch-migration wins are all due to weak baselines (requires full-text audit).
- That migration blackout is calibrated (requires Tier-2 measurement).
- That real-map traces produce the same or different result (held-out test still pending).

## Recommended next actions

1. Read the full texts of 5–8 DRL switch-migration papers and build a baseline/cost/seed table.
2. Run a blackout sensitivity sweep on B1 budget-2 vs B2 vs B4 at 250v; find ranking-flip points.
3. Build a small offline oracle/ILP for switch assignment to quantify Jain headroom.
4. Add operational metrics (max-controller load, overload duration, p99) and adopt CI reporting.
5. Only after those, decide whether the thesis is a benchmark/negative-result study or whether a bounded positive result exists in the blackout/high-utilization regime.
