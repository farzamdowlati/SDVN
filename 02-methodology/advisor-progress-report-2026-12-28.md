# Advisor Progress Report — SDVN Load Balancing with DQN+LSTM

**Date:** 2026-12-28  
**Thesis title:** Load-Balancing in Distributed SDVN controllers with DQN+LSTM  
**Purpose:** request a critical review of the current work, claims, weaknesses, and next priorities.

## 1. Scope and problem

The thesis addresses control-plane load imbalance in distributed software-defined vehicular networks (SDVNs). Vehicles move between roadside units; handovers and traffic bursts can overload one controller while another has spare capacity. The control action is migrating a switch/RSU's controller association.

The approved scope excludes controller placement and data-plane traffic engineering. Vehicle handover is treated as an environmental disturbance; controller migration is the system action. The committed architecture is an LSTM load forecast feeding a DQN migration policy. A recurrent-policy (DRQN-style) model is an internal comparison, not a replacement for the approved architecture.

## 2. Work completed

1. Froze the proposal-to-experiment traceability and scope decisions.
2. Repaired the Tier-1 NumPy tick simulator contract:
   - fixed seven-action space at three controllers, with action masks;
   - response timestamps instead of queue-length latency;
   - real reward accumulation;
   - integer handover counts;
   - overload persistence window;
   - normalized observations for learning agents;
   - deterministic seeding for environment, Torch, replay sampling, and action exploration;
   - mobility metrics: lead time, handover-induced migrations, handover-storm imbalance, and 2T re-migration reporting;
   - optional migration-blackout model and `blackout_ticks` metric.
3. Implemented and compared:
   - B0 static;
   - B1 greedy;
   - B2 threshold;
   - B3 random;
   - B4 stacked-window DQN;
   - B5 LSTM forecast → DQN;
   - R1 recurrent-policy DQN ablation.
4. Ran a deterministic multi-seed protocol: 100 vehicles, 3 controllers, 15 RSUs, `mu=45`, hotspot multiplier 5, 200 ticks, 10 training seeds (0–9), 3 evaluation seeds (0,1,2), 10 training episodes.
5. Investigated why early learned agents lost to B1 and fixed four real causes: unseeded training, short-training no-op collapse, raw observation scale, and an LSTM forecast worse than persistence.

## 3. Main results

### Standard scenario (mean ± standard deviation over 30 evaluation rows)

| Policy | Jain fairness | p95 response | Migrations | Migration cost |
|---|---:|---:|---:|---:|
| B0 static | 0.747 ± 0.081 | 3.00 | 0.0 | 0.0 |
| B1 greedy | 0.992 ± 0.007 | 1.00 | 58.7 | 248.1 |
| B2 threshold | 0.840 ± 0.012 | 2.00 | 0.7 | 3.1 |
| B3 random | 0.991 ± 0.008 | 1.00 | 64.3 | 272.0 |
| B4 DQN | 0.969 ± 0.031 | 1.00 | 5.1 | 21.8 |
| B5 LSTM→DQN | 0.947 ± 0.077 | 1.20 | 4.6 | 19.5 |
| R1 recurrent DQN | 0.960 ± 0.039 | 1.03 | 5.7 | 24.3 |

### Migration-blackout sensitivity (5-tick blackout, 0.5 target-service multiplier)

| Policy | Jain fairness | p95 response | Migrations | Blackout ticks |
|---|---:|---:|---:|---:|
| B1 greedy | 0.700 | 2.00 | 59.7 | 201.3 |
| B2 threshold | 0.840 | 2.00 | 0.7 | 3.3 |
| B4 DQN | 0.810 | 2.47 | 1.5 | 5.5 |
| B5 LSTM→DQN | 0.790 | 2.60 | 1.9 | 6.6 |
| R1 recurrent DQN | 0.810 | 2.47 | 1.1 | 3.6 |

## 4. Interpretation of results

- B1 has the best raw fairness, but achieves it with about 59 migrations.
- B4 reaches nearly the same fairness and p95 latency with about 11× fewer migrations and lower cost.
- B5 is slightly weaker than B4 and has one collapsed seed; the LSTM forecast does not yet provide a consistent advantage.
- R1 does not beat B4; recurrence in the policy is not justified by this experiment.
- Under the migration-blackout model, the learned policies beat B1 on fairness because B1's high migration rate creates many blackout controller-ticks.
- Lead time is essentially zero; there is no evidence of proactive migration before overload.
- Candidate-switch load context was tested and did not improve results; it was reverted.

## 5. Main weaknesses and risks

1. Tier-1 is a synthetic ring-road simulator; it lacks SUMO/real trace mobility and real wireless/OpenFlow control-plane effects.
2. Tier-2 Mininet-WiFi + Ryu validation has not started.
3. B6 Marwein-style comparison is still missing; this is required by the approved proposal.
4. The blackout model is an unvalidated sensitivity parameter; its magnitude is not based on a measurement yet.
5. B5 (the approved architecture) is weaker than B4 and has a collapsed seed; the architecture claim is not yet supported.
6. The simulator's action-slot mapping changes switch identity as load rankings change; the observation does not include switch-level state. A candidate-context fix was tested but did not help in the current regime.
7. The evaluation covers one fixed scenario and one blackout setting; density, service-rate, mobility, and masking matrices are incomplete.
8. Latency is quantized by tick granularity; absolute latency values should not be presented as deployment claims.
9. B1 sees full simulator state and is a strong heuristic; the learned agents receive summarized observations.
10. Literature novelty claim is not final; several close recent competitors still require full-text verification.

## 6. Questions requiring correction

1. Is the cost-efficiency/mobility claim sufficient, given that we do not beat B1 on raw Jain fairness? Or must the thesis demonstrate raw Jain superiority?
2. Given B4 > B5 > R1 here, should B5 remain the primary architecture, or should the thesis reframe the contribution around cost-aware learning with B5 as a negative/neutral result?
3. Should the next priority be B6 Marwein comparison, SUMO trace intake, or Tier-2 Mininet-WiFi/Ryu validation?
4. Is the migration-blackout model acceptable as a sensitivity experiment without hardware calibration, or does it weaken the thesis?
5. Which scenario should be the primary pre-registered regime: 100 vehicles at fixed `mu=45`, or a density/service-rate matrix?
6. What claims should be removed or made more conservative before further work?

## 7. Proposed immediate next steps

1. Pre-register the density × μ × blackout scenario matrix.
2. Implement the B6 Marwein-style baseline.
3. Add SUMO trace-backed mobility.
4. Build the Tier-2 Mininet-WiFi + Ryu fidelity vignette.
5. Finish full-text checks of the closest recent competitors.
6. Rewrite the result claim around the multi-objective trade-off if the advisor agrees.

## 8. Request

Please evaluate this report critically. Identify what is wrong or unsupported, what claim should be dropped, what evidence is missing, and what order of work you recommend. I will use the corrections to revise the thesis plan before proceeding.
