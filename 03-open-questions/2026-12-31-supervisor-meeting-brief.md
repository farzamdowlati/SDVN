# Supervisor meeting brief — honest status and decision request

**Date:** 2026-12-31  
**Purpose:** present the actual result and ask for a scope decision.

## One-sentence truth

The evaluated learned policies did **not** beat strong deterministic heuristics: B1 greedy is best, and a Marwein-inspired load-aware heuristic also beats the DQN; the thesis currently supports a **bounded negative/comparative result**, not a DQN+LSTM superiority claim.

## Key evidence

- Synthetic 250v/μ45, util 0.95: B1 `0.965`; B6 Marwein-style `0.960`; B4 DQN `0.905`.
- LuST 08:00 / 175 s: B1 `0.944`; B6 `0.912`; B4 `0.837`; B1 full action set `0.986`; B4 full `0.780`.
- B4 loses while migrating more: LuST B6 `2` migrations vs B4 `22.2`.
- B6 gate removed: `0.936` with `3` migrations — so the queue gate is not the cause; analytic per-RSU load + min-max choice is the strong part.
- B6 is a **policy-logic adaptation**, not a Marwein replication: Marwein 2024 does OBU→RSU vertical handover with 0-1 programming/MATLAB, not controller switch migration or DQN.
- Tier-2: Mininet-WiFi/Ryu verifies execution of a 22-event migration schedule (`22/22`; `15.7 ms` mean gap) but does **not** validate simulator queue/Jain metrics.
- Blackout: B1 Jain flat over `0–1000 ms`; report as an uncalibrated limitation, not a contribution.
- Accounting is clean (`offered = served + dropped + queued`, residual `0`); 46 tests pass.

## What is solid

- Reproducible simulator + real-map traces + Tier-2 execution pilot.
- Honest negative result against B1 and B6-adaptation.
- Diagnosis: B4 over-migrates, is partially observed, fails to exploit loads/full action set; exact cause remains underdetermined.
- Multi-window real-map evidence (LuST 08:00, 18:00; InTAS) and a bounded WP5 matrix.

## What is weak / unknown

- B4 failure cause not fully isolated; action-space/observation/reward/optimization effects are entangled.
- B6 has privileged per-RSU load and is not an equal-information baseline.
- Newer windows have single training seeds; no full WP5 seed-variance matrix.
- Blackout calibration is uncalibrated; Tier-2 is execution-only.

## Decision requested from supervisor

Which path is acceptable for the thesis?

1. **Accept the bounded negative/comparative result** and write now; document all confounds/limitations as future work.
2. **Reframe to RSU traffic load / vehicle→RSU association** (closer to Marwein’s actual paper) and build a new simulator/action model if time allows.
3. **Authorize one targeted follow-up** (e.g., B4 tuning under matched information/action space) before freezing.

Advisor’s own earlier recommendation: one bounded matched-action experiment, then freeze and write; that experiment is done (B4 full action `0.780` vs B1 full `0.986`).

## What not to claim

- Do not say we reproduced or lost to Marwein; say “Marwein-inspired adaptation.”
- Do not say DQN/LSTM cannot solve migration; only that the evaluated configuration did not show an advantage.
- Do not claim blackout robustness, Tier-2 fairness fidelity, or full WP5 completion.

## Files to show

- `02-methodology/2026-12-31-20-pre-writing-summary.md` (full results)
- `02-methodology/2026-12-31-21-matched-action-space.md` (matched table)
- `02-methodology/2026-12-31-25-marwein-cause-reframe.md` (Marwein analysis/reframe)
- `06-thesis/2026-12-31-01-thesis-reframe.md` (draft outline)
