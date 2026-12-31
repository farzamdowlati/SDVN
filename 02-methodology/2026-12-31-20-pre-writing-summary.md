# Pre-writing summary and advisor question

**Date:** 2026-12-31

## Thesis context

MSc SE thesis originally framed as *Load-Balancing in Distributed SDVN Controllers with DQN+LSTM* (proposal v05, April 2025). Three evaluation tiers were built:

- **Tier-1:** synthetic tick simulator (3 controllers, 15 RSUs; 250 vehicles, μ=45 primary regime).
- **Tier-1.5:** SUMO traces (LuST and InTAS) aggregated to per-RSU demand/handover ticks.
- **Tier-2:** Mininet-WiFi + Ryu + OVS on Acer for control-plane feasibility/timing.

## Results

### Synthetic Tier-1
- Primary 250v/μ=45, util 0.95: B0 `0.794 ± 0.017`; B1 `0.965 ± 0.005`; B2 `0.917 ± 0.044` (0 ms blackout) / `0.951 ± 0.005` (1000 ms); B4 `0.905 ± 0.018` (20-seed check) / `0.895 ± 0.044`; B6 `0.960` / `0.963`; B5/R1 showed no gain over B4/B1.
- Stress grid (util 0.74/0.85/0.95 × blackout 0/10/32/100/1000 ms): B1 Jain is flat across blackout; no learned-policy win. B1 is blackout-blind; blackout sensitivity cannot be claimed from B1 load Jain.

### Real-map Tier-1.5
- **LuST WSL 08:00 / 175 s:** B0 `0.782 ± 0.000`; B1 `0.944 ± 0.005`; B2 `0.884 ± 0.007`; B6 `0.912 ± 0.001`; B4 `0.837 ± 0.038` (5 train seeds × 5 eval seeds, 50 ep).
- **LuST WSL 18:00 / 60 s:** B0 `0.808`; B1 `0.939 ± 0.009`; B2 `0.862 ± 0.007`; B6 `0.895 ± 0.002`; B4 `0.922` (single train seed, 200 ep).
- **LuST Acer 08:00 / 175 s:** B0 `0.807`; B1 `0.943 ± 0.002`; B2 `0.884 ± 0.010`; B6 `0.912 ± 0.004`; B4 not run. Mean vehicles/tick `609.5` vs earlier WSL `1552.6`; rankings agree.
- **InTAS Acer 08:00 / 175 s:** B0 `0.670`; B1 `0.937 ± 0.005`; B2 `0.816 ± 0.022`; B6 `0.857 ± 0.004`; B4 `0.751` (single train seed, 200 ep).
- B1 is first in every scenario/window. B4 is below B1 everywhere and below B2/B6 except the 60 s window; no learned-policy win.

### Metric accounting and B6 audit
- Added `offered_requests`, `served_requests`, `served_fraction`, `queue_remaining`, `accounting_residual`; identity `offered = served + dropped + queued`, residual `0.0`; all 46 tests pass.
- B6 Marwein audited: uses only observable queue/`_rsu_load_est` and legal actions; no oracle/future leak; seed-100 synthetic B6 `0.9538` vs B1 `0.9659`; genuine strong policy-logic baseline, not hidden B1.

### B4 diagnosis
- B4 50 ep `0.801` / 22.2 migrations; 500 ep `0.816` / 24.0 migrations — not undertraining alone.
- B4 action histogram: `87.3%` no-op, 111 non-no-op moves vs B1 45; B4 is mis-acting, not passive.
- Behavior cloning of B1: current obs nonzero accuracy `0.775`, rollout Jain `0.914`; obs + top-3 RSU loads `0.843`, rollout `0.930`; both below B1 `0.944`.
- B4 + top-3 RSU loads 500 ep: `0.792` — worse; observability not the main bottleneck.
- Sol test: B1 restricted to B4 legal actions beats B4 discounted return by `+11.69 [8.72, 14.30]`, Jain component `+12.55`, cost `+1.87`, overload `-3.87`, remig `+1.14`; full B1 preferred action is outside B4 top-3 action table on `154/175` ticks (`88%`). Action-space restriction is a major confound; cause remains underdetermined (reward/optimization consistent, not proved).

### Tier-2
- Acer Mint: Mininet-WiFi 2.7 + Ryu 4.34 + OVS OF13; 15 APs/15 stations/3 controllers.
- Handover fixed with `roam_switch` + `autoAssociation=False`: 5/5 recover, max reply gap `~0.229 s`.
- 15-AP controller re-pointing: mean gap `24.5 ms` vs baseline `20.2 ms`.
- B4 policy schedule replay: 22/22 controller changes verified, reply gap mean `15.7 ms`, max `39.6 ms`.
- Tier-2 validates control-plane execution/timing only; no queue/load Jain fidelity; station handover and controller re-pointing are separate mechanisms.

### Blackout calibration
- Tier-2 anchors: controller re-point `15.7–24.5 ms`, handover `~229 ms`.
- Sweep `0–1000 ms`: B1 Jain flat `0.9437–0.9445`; B4 served fraction collapses at `1000 ms` (`0.713`); B1 served stable (`0.803–0.806`). Report blackout as uncalibrated limitation, not contribution.

## Advisor gate and reframing

Sonnet-5.5 and GPT-6.2-Sol both scored the project **5/10** and agreed the defensible thesis is a **bounded negative result / comparative evaluation**, not a DQN+LSTM novelty claim or a completed cost-aware regime map.

Safe framing:
> In a migration-cost-aware SDVN simulator and real-map traces, a greedy budgeted heuristic outperforms DQN+LSTM on load Jain across tested settings. Learned policies showed no demonstrated advantage; Tier-2 only verifies migration-schedule execution on an OpenFlow control plane; blackout remains a sensitivity limitation.

## Remaining work

- Full WP5 matrix/ablations/Pareto/transfer not completed; minimal WP5 table done.
- B4 action-space confound not resolved (full RSU action set vs current top-3).
- Single train seeds on newer windows; no training-seed variance except LuST 08:00.
- WP1 admin, supervisor sign-off, final thesis tables/BibTeX/threats-to-validity/defense.

## Question for the advisor

Given the current evidence and time, should I **close with the bounded negative-result thesis** now (documenting the B4 action-space confound and missing WP5 matrix as limitations), or spend a final block **matching B4's action space to full B1** to determine whether the failure is optimization or action-space restriction? Which choice is more defensible to a committee?
