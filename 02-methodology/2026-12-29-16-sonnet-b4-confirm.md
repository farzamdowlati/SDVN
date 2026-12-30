---
title: "Sonnet-5.5 confirmation: B4 20-seed result"
date: 2026-12-29
tags: [thesis, advisor, sdvn]
model: claude-sonnet-5-5
reasoning_effort: high
---

# Sonnet-5.5 confirmation: B4 20-seed result

**Verdict:** The blocker is resolved as characterized, not eliminated. The earlier 0.871 does not reproduce as a mean, and B4 is seed-sensitive.

**Defensible claim:** At 0.95 utilization, over 20 training seeds × 5 eval seeds, B4 DQN has mean load Jain 0.905 [0.897, 0.913] at 0 ms and 0.895 [0.876, 0.913] at 1000 ms. Per-seed means range from 0.821 to 0.967. B4 is below B1 budget-2 (0.965) in both cells, with non-overlapping CIs. B4 is below B2 only at 1000 ms (0.951). No blackout effect on B4 is supported, because the two CIs overlap.

**Corrections to the report:**
- Don't say B4 is below B2 at 0 ms. B2's CI [0.878, 0.946] contains B4's mean, so that comparison is indeterminate.
- "Small-sample artifact" is an inference. 0.871 lies inside the 20-seed range at 1000 ms. Say "not reproducible as a mean" instead.
- B4 beating neither classical policy is true only as a comparison of means. A few B4 seeds match or exceed B1.

**Single next task:** Compute paired bootstrap differences (B4−B1 and B4−B2) on matched eval seeds, for both blackout cells. Use them to replace the overlapping-CI reasoning, then freeze the claim text.
