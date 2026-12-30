---
title: "Sonnet-5.5 final go/no-go on latest results"
date: 2026-12-29
tags: [thesis, advisor, sdvn]
model: claude-sonnet-5-5
reasoning_effort: high
---

# Sonnet-5.5 final go/no-go on latest results

**(1) Blockers resolved?** Mostly. The reset bug, B0 inclusion and oracle rebuild are done, and the oracle caveats are stated honestly. Two things remain open:
- B1 shows exactly 0.965 in all 9 cells. Static B0 being constant is plausible, because Jain is scale-invariant. B1 being identical across blackout 0 to 1000 ms is not plausible if migration overhead is applied, since the oracle itself shows B1's max load changing with utilization. Until explained, this could be a bug.
- No seed variance or confidence intervals are reported, and "training variance" is asserted rather than shown. B4's 0.871 at 0.95/1000 ms is unexplained.

**(2) Claims**

Defensible: in this simulator, over the tested grid, load balancing gives large headroom over static (Jain 0.794 → 0.965). A simple budget-limited heuristic (B1) matches or beats the learned agent in every cell. B4 is at best comparable to B2 at moderate utilization and degrades at high utilization with long blackout.

Not defensible:
- That DQN outperforms the heuristics, or is robust to blackout or utilization.
- That B1 is near-optimal. The oracle still shows 0.11–0.14 max-load headroom, and it is an optimistic static bound that measures max load, not Jain.
- Any blackout-sensitivity claim for B1.
- Any significance claim without intervals.
- Any claim that "variance" explains B4's non-monotonicity.

**(3) Next task:** Diagnose B1's invariance. For B1 in every cell, log migration count, executed versus blocked migrations, and the migration overhead applied. Confirm that blackout actually affects B1's load, and report `jain_load_excl_migration_mean` alongside `jain_mean`. If it's a bug, fix and rerun. If it's genuine, explain it in the report, then add mean ± CI across seeds.
