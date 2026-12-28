# Scope adjudication — thesis implementation

**Basis:** approved proposal v05 and repository decisions through commit `4b7e968`.

## Decisions

### 1. What is being balanced?

The thesis balances the **control-plane workload assigned to distributed SDVN controllers** by changing the controller association of RSUs/switches. The primary action is a switch/RSU migration from one controller to another.

The thesis does not solve controller placement, controller-instance scaling, route optimization, or data-plane/server load balancing. Those areas may appear in related work and baseline discussion, but they are not primary action spaces.

### 2. Handover versus migration

A **vehicle handover** occurs when a vehicle changes its serving RSU/zone. It is an environmental event that changes demand and can create a control-plane burst.

A **controller migration** occurs when the agent changes the controller responsible for an RSU/switch. It is an intervention with synchronization and reassignment cost.

They must be counted, plotted, and interpreted separately. The approved proposal's wording about “switch handover” is operationalized as controller reassignment/migration churn in the implementation, with the terminology correction documented in the thesis.

### 3. Architecture reading

The approved proposal is implemented as written:

`mobility/load history → LSTM load forecast → DQN decision`

A recurrent-DQN/LSTM state encoder and a stacked-window/memoryless DQN are internal architecture comparisons. They test whether recurrence in the policy is useful, but neither silently replaces the approved pipeline as the primary system.

### 4. Environment tiers

- **Tier 1:** seeded abstract NumPy tick environment used for training, ablations, and controlled statistical experiments.
- **Tier 2:** Mininet-WiFi + Ryu validation of one trained policy under a reproducible scenario. This preserves the approved emulation deliverable; it does not replace it with an abstract simulation.

The synthetic ring-road scenario is a controlled test scenario. SUMO/FLOWS/NGSIM/HighD traces are introduced only through a versioned schema and are not claimed to be used until ingestion and replay are implemented.

### 5. Baselines

B0–B3 are sanity and classical baselines. B4 is a stacked-window/memoryless DQN. B5 is the approved LSTM-forecast → DQN pipeline. The recurrent-DQN encoder is an internal comparison. B6 is the mandatory Marwein-style hierarchical/policy-logic comparison, labeled explicitly as a policy reproduction when exact same-simulator reproduction is not possible.

### 6. Scenario scope

The first complete experiment uses the controlled ring-road scenario to isolate cause and effect. Mobility intensity, density, controller count, demand hotspot, and observability masking become explicit scenario factors. Highway/urban transfer is a later generalization experiment and is not assumed to be solved by the first scenario.

### 7. Claims discipline

The thesis may claim a contribution only after full-text verification of the nearest recent competitors and after the policy is compared against the mandatory reference and strong architecture rivals. It must not claim “first ever” or “real vehicle movement” unless the evidence and implementation support those words.
