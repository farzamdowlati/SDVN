---
title: "GPT-6.2-Sol review of project state"
date: 2026-12-30
tags: [thesis, advisor, sdvn]
model: gpt-6.2-sol
reasoning_effort: high
---

# GPT-6.2-Sol review of project state

1. **STRONGEST CONTRIBUTION:** Bounded negative result: budget-2 greedy outperformed DQN on load Jain in paired synthetic comparisons and ranked first on the held-out LuST window (.940 vs .837 for DQN). Neither recurrent variant improved on DQN in Tier 1.
2. **BIGGEST UNWARRANTED CLAIM:** Blackout robustness. Greedy’s unchanged Jain (.965) across 0–1000 ms shows that the reported score does not distinguish blackout conditions for that policy—not that control service is unaffected.
3. **CRITICAL MISSING EXPERIMENT:** Paired closed-loop emulation of greedy, threshold, and DQN under matched traffic and migration caps across independent LuST windows. Measure migration interruptions, p95 control latency, and deadline misses alongside Jain.
4. **WEAKEST METHODOLOGICAL POINT:** One 175 s traffic window at 3× scale with synthetic RSUs and constant per-vehicle demand cannot establish transfer. Five DQN seeds repeat training, not traffic sampling; 50 episodes do not establish convergence.
5. **ONE NEXT ACTION:** Run a minimal Mininet-WiFi/Ryu pilot: repeat one RSU migration under fixed offered load and measure the control-response gap against a no-migration baseline.
