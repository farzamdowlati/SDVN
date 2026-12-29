# Migration blackout in SDN — literature and hardware reality

**Date:** 2026-12-28  
**Purpose:** establish whether switch-migration blackout is a real SDN effect, what causes it, what evidence exists, and what to measure in Tier-2.

## Short answer

Yes. **Switch-migration blackout is a real, named SDN problem.** The 2025 IET Networks survey defines it as “a temporary disruption in switch-controller communication during migration, potentially causing packet loss or delays.” BalCon/BalConPlus (JSAC 2019) explicitly treat blackout as an adverse effect; the 2024 IEICE paper defines migration blackout time as the interval in which the controller temporarily stops processing messages, which can violate delay requirements.

The downloaded papers establish the phenomenon and its mitigation, but they do **not** provide a direct physical-hardware measurement of blackout duration. The strongest evidence is a Ryu-based prototype/testbed and simulation study (BalCon), plus a later analytical/optimization model. For the thesis, blackout is defensible as a **modeled sensitivity parameter**, but its magnitude must be measured in Tier-2 or taken from a clearly cited source.

## Evidence from the downloaded papers

### 1. Naji et al. 2025, IET Networks survey

DOI: `10.1049/ntw2.70015`  
Local file: `~/Downloads/IET Networks - 2025 - Naji - A Survey of Load Balancing Approaches Based on Switch Migration in Software%E2%80%90Defined Networks-2.pdf`

- Defines **Switch Migration Blackout** as a temporary disruption in switch-controller communication during migration, potentially causing packet loss or delays.
- Says BalConPlus is protected from switch migration blackout and does not cause service interruptions.
- Says BalConPlus ensures **32 ms response time (best-in-class) by avoiding migration blackouts**.
- Notes that migration/load-balancing mechanisms must operate in milliseconds for latency-sensitive media flows.

Caveat: the survey’s 32 ms figure is a secondary summary of another paper; treat it as a reported response-time benchmark, not as a measured blackout duration.

### 2. BalCon / BalConPlus 2019, IEEE JSAC

DOI: `10.1109/jsac.2019.2894237`  
Not locally downloaded; abstract/metadata verified via OpenAlex.

- Proposes BalCon and BalConPlus for dynamic switch-to-controller mapping.
- States that BalConPlus is **immune to the switch migration blackout and does not cause any service disruption**.
- Says BalCon is suitable where the network does not require serial processing of switch requests; BalConPlus is for scenarios that do.
- Reports a **prototype testbed based on the open-source SDN framework Ryu** to verify practicality and effectiveness; experiments confirm the simulations.
- Says BalConPlus is immune to switch migration blackout, an adverse effect in the baseline BalCon.

### 3. IEICE Transactions on Communications 2024, migration-blackout model

DOI: `10.23919/transcom.2024ebp3044`  
Not locally downloaded; abstract/metadata verified via OpenAlex.

- Defines migration blackout time as the time when the controller temporarily stops processing messages after controller assignment/placement changes.
- Says blackout can cause failure to meet delay requirements between switches and controllers.
- Proposes a controller-assignment/placement model to minimize blackout time.
- The proposed procedure lets each switch be controlled by multiple controllers through a load-balancing platform; status messages can be sent to multiple controllers so they can be processed in order and blackout can be avoided.
- Baseline model always incurs migration blackout when assignment changes.

### 4. Other downloaded papers

- **SAR-LB 2021, Electronics** (`10.3390/electronics10020162`): uses switch-migration time as an operational cost and assumes inference overhead is small relative to total switch migration time; it does not define or measure blackout directly.
- **Mohd Warip et al. 2019, IOP Conf. Ser. Mater. Sci. Eng. 557 012021**: distributed SDN controller switch-migration testbed with Ryu/OpenFlow; the downloaded paper does not use the term “blackout” and provides no blackout measurement.

## Mechanism in plain terms

A switch is normally managed by one controller. During migration, control of the switch must move from the old controller to the new one. There is a period in which control messages (for example OpenFlow PACKET_IN/flow-rule operations) are not being handled normally: the old controller may have released the switch, the new controller may not yet be ready, or state/synchronization work may delay processing. During that interval, control-plane requests can be delayed or dropped.

Blackout is therefore different from the steady-state queueing latency in our simulator. It is a **transient event caused by the migration operation itself**, not just a permanent cost coefficient.

## What is solid, what is not

Solid:

- The term is used in peer-reviewed SDN literature.
- BalConPlus is explicitly designed to avoid blackout/service interruption.
- The 2024 model treats blackout as a cause of delay violations.
- Our optional simulator parameter is conceptually justified.

Not yet solid from these sources:

- No direct physical-hardware measurement of blackout duration in milliseconds.
- No measurement of how blackout scales with switch count, controller load, OpenFlow version, or hardware vendor.
- The 32 ms figure is a response-time claim in a survey, not a measured blackout duration.
- We do not know whether our 5-tick, 0.5-service blackout is realistic; it is a sensitivity setting, not a calibrated model.

## Tier-2 measurement protocol we should use

1. Build a minimal Ryu + OpenFlow testbed with one or more switches and two controllers.
2. Record exact start/end timestamps for the migration procedure: controller role change, switch reassignment, state synchronization, and first successful control message after migration.
3. Measure control-plane PACKET_IN/response latency and packet loss during migration, not only steady-state throughput.
4. Repeat with different migration procedures: baseline Break-before-make vs make-before-break/multi-controller overlap (the BalConPlus idea).
5. Report per-migration duration distribution (median, p95, max), controller load, switch count, and OpenFlow switch type.
6. Use that measured range to replace the current arbitrary blackout parameter in Tier-1 sensitivity sweeps.

## Consequence for the thesis

- Cite this note when justifying blackout as a real effect.
- Do not present blackout-5 as a calibrated result; describe it as an unvalidated sensitivity.
- Prefer a **break-even blackout curve** over one arbitrary point: find the blackout length at which migration cost outweighs fairness gain.
- Tier-2 should be small and focused: one purpose is to measure actual migration disruption and ground the blackout parameter.
