---
title: "Opus-5.5 question list for internet research"
date: 2026-12-29
tags: [thesis, supervisor, sdvn, research-questions]
model: claude-opus-5-5
reasoning_effort: high
---

# Opus-5.5 question list for internet research

# Research Questions for the Internet-Research Phase

## 1. How strong are the baselines in published learned switch-migration papers, and under what conditions do they claim wins?

- **Why it matters:** Our central finding is that learned policies lose to a budget-limited greedy. If published DRL wins rely on weak baselines (random, static, unbudgeted threshold), ignored migration cost, or overlapping train/test seeds, our negative result becomes a defensible correction rather than an anomaly.
- **What to look for:**
  - DRL- and MARL-based controller load-balancing and switch-migration papers from 2018–2026 (IEEE TNSM, JSAC, ToN, Computer Networks, INFOCOM).
  - Surveys on SDN controller load balancing.
  - For each paper, record:
    - baselines used
    - whether migration count or cost is reported
    - utilization regime
    - number of seeds and whether CIs are given
    - whether code is released
- **How we'd use it:** Build a comparison table for the related-work chapter. Pick one or two published settings to approximate in our simulator, to test whether their reported gains survive a budgeted greedy baseline.

## 2. What does a switch migration actually cost in real controllers?

- **Why it matters:** Blackout is our least calibrated parameter, and it decides how much migration count matters. If realistic blackout is large, B1's 2 migrations versus B2's 8.3 becomes a major advantage. If it is negligible, the comparison rests on Jain alone.
- **What to look for:**
  - ElastiCon (Dixit et al., HotSDN 2013 and follow-ups) migration-protocol timings.
  - ONOS and OpenDaylight mastership-change and failover benchmarks.
  - OpenFlow role-request latency measurements.
  - Packet-in loss or delay during migration.
  - Distributed-controller consistency papers (Raft/Atomix-based).
  - Values to extract: ms per migration, packets dropped or delayed, dependence on flow-table size and RTT.
- **How we'd use it:**
  - Calibrate the blackout model to a cited range and run a sensitivity sweep.
  - Present results as a fairness-versus-disruption Pareto frontier rather than a single Jain number.
  - Identify the blackout values at which policy rankings flip.

## 3. What do real vehicular traces say about load dynamics?

- **Why it matters:** Our synthetic realism knobs (moving hotspot, platoon correlation, Fano 0.97→1.30) need empirical anchoring. Whether learned or predictive policies have any exploitable signal depends on how predictable real load is at the controller-domain timescale.
- **What to look for:**
  - SUMO scenarios: TAPASCologne, LuST (Luxembourg), MoST (Monaco), Bologna.
  - Taxi GPS datasets: T-Drive, Roma taxi, NYC TLC.
  - Cellular or V2X handover datasets.
  - Statistics to extract per RSU or cell:
    - arrival burstiness (Fano/index of dispersion)
    - diurnal and periodic structure
    - hotspot drift speed
    - autocorrelation horizon
- **How we'd use it:**
  - Justify or recalibrate our synthetic parameters.
  - If feasible, replay one real trace through the simulator.
  - Measure the forecastability horizon and compare it with the migration decision interval. If the horizon is shorter than the actuation lag, that explains why forecasting did not help.

## 4. In analogous systems, under which regimes do predictive or learned controllers beat reactive heuristics?

- **Why it matters:** Before declaring learning unhelpful, we should test the regimes where the literature says it should help. This also tells us whether our valid regime (util 0.74) is simply too easy.
- **What to look for:**
  - Predictive versus reactive comparisons in:
    - cloud autoscaling
    - VM and container live migration
    - O-RAN / mobility load balancing
    - CDN and server load balancing
  - The conditions under which gains appear, especially:
    - utilization near saturation (>0.85)
    - actuation delay comparable to the load-change timescale
    - strong periodicity
    - multi-step coupling between actions
    - partial observability
- **How we'd use it:** Design 2–3 targeted stress regimes, such as high utilization, delayed actuation, or periodic hotspots, as the fair best case for B4/B5/R1. A loss there makes the negative result robust. A win there gives a bounded positive result with a clear regime map.

## 5. How much headroom exists above greedy?

- **Why it matters:** If B1 is already near the oracle optimum, no policy can win by much, and the negative result follows from the problem structure rather than from poor training.
- **What to look for:**
  - Theory on online load balancing and makespan: greedy/LPT approximation bounds and competitive ratios for online reassignment with a migration budget.
  - Submodularity or monotonicity of fairness objectives under limited moves.
  - Switch-migration ILP formulations used as offline optima in prior papers.
- **How we'd use it:**
  - Compute an offline or oracle upper bound in our simulator using an ILP or exhaustive search with future knowledge, at small scale.
  - Report the "learnable headroom" (oracle Jain minus B1 Jain) per regime.
  - This directly frames how much any learned method could gain.

## 6. What are the known evaluation pitfalls for DRL in networking, and is Jain's index the right metric?

- **Why it matters:** Reviewers will probe both our RL training (could the DQN be undertrained or poorly designed?) and our metric choice. Jain's index compresses near 1, ignores absolute overload, and may structurally favor greedy.
- **What to look for:**
  - Henderson et al., "Deep RL that Matters."
  - Agarwal et al., "rliable" (NeurIPS 2021): IQM, stratified bootstrap CIs.
  - Yan et al., Puffer (NSDI 2020): simulation-trained ABR fails in the wild.
  - Critiques of ML-for-networking evaluation.
  - SDN load-balancing papers that use other metrics:
    - max controller utilization
    - overload probability
    - response-time tail (p95/p99)
    - packet-in queueing delay
- **How we'd use it:**
  - Adopt rliable-style reporting.
  - Add one or two operational metrics, such as p99 controller response time and overload time fraction, alongside Jain.
  - Include a short threats-to-validity section on RL design, covering reward, state, and hyperparameter search effort.

## 7. Is there an accepted open benchmark for SDVN controller load balancing, and is a "benchmark + strong baselines + calibrated blackout" study publishable?

- **Why it matters:** This is our main redirection option. If the field lacks a reproducible benchmark, our simulator, protocol, and negative results can become the contribution.
- **What to look for:**
  - SDVN surveys (IEEE Communications Surveys & Tutorials, Vehicular Communications) and controller-placement and migration surveys, noting their stated open problems.
  - GitHub repos for SDVN simulators (Mininet-WiFi, Veins+SDN, OMNeT++/SUMO setups).
  - Venues that accept benchmark or negative-result papers:
    - NeurIPS Datasets & Benchmarks
    - ML-for-systems workshops
    - IEEE TNSM reproducibility-oriented papers
- **How we'd use it:** Decide whether to frame the thesis around the benchmark and evaluation methodology, with learned policies as one evaluated family, and identify the precedent papers to cite for that framing.

## Suggested order

Explore 2 → 1 → 5 → 4 → 3 → 6 → 7.

- **2 and 1** fix the cost model and the competitive landscape.
- **5 and 4** tell us whether any regime remains where learning could win.
- **3, 6 and 7** shape realism, methodology, and the final framing.

For each question, bring back source citations, the extracted numbers or tables, and a one-paragraph "implication for us."
