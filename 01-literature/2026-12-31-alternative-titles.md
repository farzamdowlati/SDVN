# arXiv-backed alternative titles / framings (least-change first)

**Date:** 2026-12-31  
**Constraint:** avoid reopening the approved scope with the committee; preserve as much of the original title as possible.

**Approved/original title:** *Load-Balancing in Distributed SDVN Controllers with DQN+LSTM*

## Ranked alternatives

### 0. No title change (smallest administrative change)
Keep the original title. In the abstract/introduction, write: “This thesis evaluates the DQN+LSTM configuration against threshold heuristics and reports a bounded negative/comparative result.”
- Pro: no committee title approval needed.
- Con: title still implies DQN+LSTM is the method; committee may ask why the thesis is mostly a negative result. Use only if the supervisor accepts this framing.

### 1. Minimal qualifier added to original title
*Load-Balancing in Distributed SDVN Controllers with DQN+LSTM: A Comparative Evaluation with Threshold Heuristics*
- Pro: keeps every original phrase; only adds a qualifier.
- Con: still leads with DQN+LSTM; safe if the thesis explains “evaluated” clearly.

### 2. Minimal method replacement
*Load-Balancing in Distributed SDVN Controllers: A Comparative Evaluation of Threshold and Learned Policies*
- Pro: same domain/problem; removes the unearned “with DQN+LSTM” promise; matches our evidence and the arXiv trend.
- Con: needs committee title update, but scope is unchanged.

### 3. Action-focused replacement
*Load-Balancing in Distributed SDVN Controllers using Switch Migration: A Comparative Study*
- Pro: keeps “Load-Balancing” + “Distributed SDVN Controllers” and names the actual actuator; avoids method claim.
- Con: drops DQN+LSTM from the title; still same experiments.

### 4. Cost/Pareto-oriented replacement
*Migration-Efficient Load-Balancing in Distributed SDVN Controllers*
- Pro: matches our migration-count/fairness evidence and the paper’s cost message.
- Con: shifts emphasis from “which policy” to “efficiency”; may need a little more rewriting.

### 5. Threshold/control-plane framing (matches closest arXiv work)
*Threshold-Based Control-Plane Load-Balancing in Software-Defined Vehicular Networks*
- Pro: aligns with `2609.14107` (threshold control-plane resizing in SDVN) and `2504.17046` (multi-threshold switch migration); describes the winning policy family.
- Con: larger rewrite; risks looking like a different thesis from the approved DQN+LSTM proposal.

### 6. Full RSU-load reframe (largest change; not recommended unless supervisor directs)
*RSU Traffic Load Balancing in Software-Defined Vehicular Networks*
- Pro: closer to Marwein’s actual OBU→RSU handover problem; `2505.07827` (MACH) shows active RSU-load/handover work.
- Con: current controller-migration simulator does not balance RSU vehicle counts; requires a new actuator/action model. Not least-change.

## arXiv evidence for the safe framings

- **2609.14107** — *Enhancing SDVN Performance via Policy-Driven Lightweight Control-Plane Resizing Strategies*: multi-controller SDVN, threshold-based RSU offloading on Mininet-WiFi/Ryu; no RL. Supports alternatives 2/4/5 and the deterministic-threshold finding.
- **2504.17046** — *Enhanced load balancing technique for SDN controllers: A multi-threshold approach with migration of switches*: direct switch-migration threshold baseline; supports alternative 3.
- **2410.16846 / 2401.05525** — DRL + control-barrier-function safe load balancing: supports the “learned policy needs constraints; unconstrained DQN can fail” discussion.
- **2501.12829** — transformer-DQN dynamic load balancing in SDN: shows the prediction→DQN family is active, but different setting; useful related work.
- **2308.02149** — AI-based load balancing in SDN survey: related-work backdrop.
- **2505.07827 (MACH)** — multi-agent RSU-centric handovers with RSU load/trajectories; relevant only if the supervisor chooses the RSU-load reframe.

## My recommendation

If the professor wants the **least committee friction**: use **0** if he accepts the negative-result framing; otherwise use **1** or **2**. They preserve the topic and experiments and only correct the title’s method promise. Do not use **6** unless the supervisor explicitly asks for a new RSU-load problem; it requires a new simulator/action model.
