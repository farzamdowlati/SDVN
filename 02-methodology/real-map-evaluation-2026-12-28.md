# Real-map SUMO with hundreds of cars — expected impact evaluation

**Date:** 2026-12-28  
**Question:** If the thesis moves from the synthetic ring-road simulator to a real road map with hundreds of cars, do the results and conclusions change? In what direction?

## Short answer

Yes, they can change materially. A real map changes **demand spatial structure, time variation, handover/burst statistics, and scale**—the exact factors that determine whether a balancing policy is easy or hard. The likely direction is: **harder, more non-stationary, burstier, and more sensitive to migration cost**. A real map may create more exploitable temporal structure for a learned or predictive policy, but our current observation and action design is not sufficient to expect the current B4/B5 to improve automatically.

## What a real map changes

| Dimension | Synthetic ring | Real-map SUMO with hundreds of cars | Likely direction |
|---|---|---|---|
| Spatial demand | Ring road plus a fixed hotspot block | Multiple centres, road intersections, local congestion and dwell zones | More heterogeneous and less predictable; static assignment worsens |
| Time dynamics | Mostly stationary | Rush hours, traffic-light phases, platoons, day/night variation | Non-stationary load; adaptation and forecasting become more relevant |
| Vehicle motion | Constant-speed ring, simple RSU geometry | Intersections, turns, variable speeds, stops, route constraints | Handovers become clustered and correlated instead of uniform |
| Handover bursts | Uniform random flow | Vehicles arrive in platoons and clusters; bursts move along roads | Burstier control-plane load; greedy policies may migrate too much |
| Scale | Fixed small topology | Hundreds of vehicles, potentially many RSUs/switches | More events and tail latency; current observation/action set may need extension |
| Fidelity | Easy but artificial | Needs calibrated traces, SUMO–Mininet integration, validation | More realistic but noisier and more expensive to evaluate |

## Evidence from the literature

- **LuST (Luxembourg SUMO Traffic) 2015** builds a 24-hour city-scale mobility scenario because realistic vehicular-network evaluation needs common realistic traffic patterns, not only synthetic flow.
- **InTAS 2022** uses Ingolstadt's real road map, buildings, bus stops, 20 real traffic-light programs, activity-based traffic demand, and validates against 24 real measurement points.
- **MoST 2018** emphasizes a 3D, intermodal urban scenario with different vehicle classes and vulnerable road users; realistic C-ITS simulation needs this heterogeneity.
- **Turin 2021** models a 600 km² urban area in SUMO; a complete wide-area model is possible, with minor simplifications.
- **An SDN-Based Vehicular Networking Platform (2026)** tightly couples SUMO mobility with Mininet-WiFi and a custom SDN controller for mobility-aware handover evaluation; this is exactly the Tier-2 architecture direction.
- **5G handover management 2022** shows that vehicular handover behavior depends on mobility and alternative-network monitoring; it cannot be represented well by a uniform ring.

## Direction for our current results

Our current best evidence is:

- At 100 vehicles / `mu=45`, the regime is underloaded (total utilization 0.302); the apparent learned-policy advantage was optimistic.
- At 250 vehicles / `mu=45` (total utilization 0.74, max controller 1.47), B2 threshold reaches Jain 0.945 with 8.3 migrations, while B1 reaches 0.956 with 60.3 migrations and learned policies are lower.

A real map is more like the second regime, not the first: **more heterogeneous, higher load pressure, more correlated bursts**. Expected direction:

1. **B0 static gets worse.** Multiple local hotspots and traffic-light platoons create larger controller imbalance than a fixed ring hotspot.
2. **B1 greedy remains a serious baseline, but its migration churn becomes more costly.** Real mobility clusters handovers; a cost-blind greedy policy may migrate repeatedly during local bursts, increasing blackout risk and re-migration.
3. **B2 threshold remains strong but may be brittle.** It can match B1 cheaply in one regime, but its threshold/hysteresis must be tuned per map/density and may fail across times of day.
4. **Learned policies face a harder distribution.** Real maps add non-stationarity and more spatial history. B4/B5 need more training data and probably better observations (switch-level context, location/time features) before they can exploit it.
5. **Prediction could become more useful—but only if patterns are learnable.** Real traffic has rush-hour and route structure; an LSTM forecast can help if the signal is present in the observations. If bursts are driven by unobserved route/traffic-light structure, forecasting remains weak and lead time stays near zero.
6. **Migration blackout/cost matters more.** More correlated handovers mean more triggers for migration; the break-even blackout curve is likely to shift and become a more meaningful contribution.
7. **p95 latency may stay uninformative.** Our tick model quantizes p95; real traffic may increase tail latency, but overload duration, max-controller load, re-migration, and blackout exposure will be better discriminators.

## What does not automatically change

- A real map does **not** guarantee that DQN/LSTM beats a tuned threshold heuristic.
- It does **not** fix our observation/action limitations: the agent still sees controller-level summaries and relative-rank action slots.
- It does **not** replace the need for disjoint evaluation seeds, training-budget sweeps, or a tuned hysteresis/migration-budget baseline.
- It does **not** make the blackout parameter calibrated; Tier-2 must measure that.

## Recommended experiment design

1. Pick one open real-map scenario first (LuST or InTAS) and one time window; do not start with a full 24-hour simulation.
2. Extract vehicle positions/speeds and RSU associations at 1 Hz; preserve the trace and exact SUMO version/config.
3. Match controller service rate to the observed demand so the primary regime has total utilization around 70–90%, and state it explicitly.
4. Replay the same trace for B0–B6/R1 with disjoint evaluation traces/seeds; report overload duration, max-controller load, migrations, re-migrations, blackout ticks, and handover-induced migrations.
5. Compare learned policies against tuned threshold, hysteresis, and migration-budget baselines—not only B1/B2 as currently configured.
6. Treat the real map as a **generalization test**, not a tuning playground: pre-register one primary cell and hold out a second map/window.
7. Run Tier-2 Mininet-WiFi + Ryu only after the real-map scenario is stable; use it to measure actual migration disruption and calibrate blackout.

## Questions for the advisor

1. Is a single real-map scenario (e.g., LuST or InTAS) the right next step, or should we first finish the tuned-baseline/training-budget diagnostics on the synthetic map?
2. Given the current observation and action design, what minimal realism should we add first: multiple hotspots/time-of-day demand, traffic-light platoons, variable speed, or more RSUs/controllers?
3. Should the real map be the primary thesis scenario or a held-out generalization test?
4. What is the right primary regime: match utilization to 70–90% of capacity, or use a fixed service rate and sweep density?
5. Should we limit the real-map study to 3 controllers and 15 RSUs to keep the comparison with B0–B6 clean?

## Sources

- LuST 2015: https://doi.org/10.1109/vnc.2015.7385539
- InTAS 2022: https://doi.org/10.52825/scp.v1i.102
- MoST 2018: https://doi.org/10.29007/1zt5
- Turin 2021: https://doi.org/10.1109/tmc.2021.3075985
- SDN-based vehicular platform 2026: https://doi.org/10.3390/app16073553
- Handover management in 5G vehicular networks 2022: https://doi.org/10.3390/fi14030087
