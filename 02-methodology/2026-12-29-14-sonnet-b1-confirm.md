---
title: "Sonnet-5.5 confirmation: B1 resolved, B4 variance unresolved"
date: 2026-12-29
tags: [thesis, advisor, sdvn]
model: claude-sonnet-5-5
reasoning_effort: high
---

# Sonnet-5.5 confirmation: B1 resolved, B4 variance unresolved

**Status:** B1 is resolved. B4 is characterized but not resolved.

- **B1 invariance:** Resolved. The diagnostic explains the constant 0.965: B1 is blackout-blind and load Jain is computed on offered load. This is not a bug.
- **B4 variance:** Not resolved. The per-seed means (0.847, 0.824, 0.836, 0.921, 0.928) show a split between seeds, but with n=5 you cannot say whether that is training variance, bimodality, or a blackout effect. "Training variance" is still an assertion, not a finding. Also state whether the CIs are over eval seeds or training seeds.

**Defensible claim:** On offered-load Jain, a 2-migration budget (B1) reaches 0.965 [0.962, 0.968] at 0.95 utilization, against 0.794 for static (B0). B1 is blackout-blind by construction, so this is a nominal load-balancing result, not blackout robustness. The DQN (B4) never beats B1 in the reported cells. At 0.95 utilization with 1000 ms blackout it scores 0.871 [0.833, 0.909] with seed-dependent performance. The oracle shows 0.11–0.14 max-load-ratio headroom over B1, but it is an optimistic static bound, not a dynamic or queueing bound. Make no blackout-sensitivity claim from load Jain, and no claim that B4's blackout behavior is non-monotone.

**Next task:** Train B4 with at least 20 seeds at 0.95 utilization with 0 ms and 1000 ms blackout. Report the per-seed distribution, bootstrap CIs over training seeds, and queue Jain and overload fraction for B1, B2, and B4.
