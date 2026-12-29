# Simulation and RL pitfalls — what the literature says

**Date:** 2026-12-28  
**Scope:** external evidence relevant to the current SDVN simulator, DQN/LSTM pilot, and next steps.

## Answer in one line

The problems we hit are not exotic: deep-RL variance and seed sensitivity, action masking, partial observability, weak simulation fidelity, migration blackout, and a real PyTorch LSTM bug are all documented failure modes. The literature supports our recent fixes and identifies four next engineering checks: deterministic multi-seed reporting, action-semantics/observability, migration-blackout modelling, and Tier-2 fidelity validation.

## What the sources say

| Source | Main finding | Implication for us |
|---|---|---|
| Henderson et al. 2018, *Deep Reinforcement Learning That Matters* | Deep RL results are hard to reproduce because of environment non-determinism and algorithmic variance; reported improvements need significance metrics and standardized reporting. | Single-seed B4/B5 comparisons are not evidence. We must report multiple seeds, variance/confidence intervals, and fixed protocols. We already found and fixed unseeded Torch/replay behavior. |
| Huang & Ontañón 2022, *A Closer Look at Invalid Action Masking* | Masking invalid actions matters increasingly as the invalid-action space grows; masking regimes need explicit evaluation. | Our action mask is justified. We should test mask-on vs mask-off behavior and ensure invalid slots can never be chosen. |
| Hausknecht & Stone 2015, *Deep Recurrent Q-Learning for POMDPs* | A recurrent LSTM in the DQN can integrate information over time; recurrence is a viable alternative to stacking frames and adapts better when observability changes. | Our B5 uses recurrence only in the forecast, not in the policy. A recurrent policy/DRQN comparison is a legitimate future ablation, especially because our observation lacks switch-level context. |
| Mininet-WiFi / ns-3 fidelity study 2016 | Mininet-ns3-WiFi integrates real-time 802.11 emulation, but fidelity must be evaluated; the paper proposes a low-cost trustworthiness indicator. | Tier-2 should be a fidelity test, not just a demo. Compare Tier-1 vs Mininet-WiFi core metrics with a reproducible scenario and report disagreement. |
| High-fidelity switch models for SDN emulation 2013 | OpenFlow switch implementations differ materially in control-path latency and throughput; emulators must reproduce these vendor-specific artifacts. | Our abstract queue model cannot claim absolute latency fidelity. Treat Tier-1 latency as relative/structural until Tier-2 validates magnitude. |
| LuST SUMO scenario 2015 | A realistic vehicular-network evaluation needs a shared, realistic mobility scenario; synthetic traffic makes protocol comparisons hard. | Our ring-road model is useful for controlled experiments but should not be presented as realistic mobility. Add a trace-backed SUMO/FLOWS scenario, or explicitly label the ring model as synthetic. |
| Trace-based wireless simulation 2019 | Trace-based simulation can repeat and reproduce real experiments more accurately than pure simulation, with >50% average accuracy gains in their study. | Next mobility tier should use recorded/simulated traces and preserve exact inputs, not only tune synthetic parameters. |
| Dynamic switch migration / BalCon 2019 | Dynamic switch-to-controller mapping can reduce imbalance with small migration cost; a prototype Ryu testbed confirms simulation direction, but the paper also notes migration blackout risk in a baseline. | Migration cost alone is insufficient; model service disruption/blackout or at least report it as a limitation and metric. |
| Migration blackout model 2024 | Controller reassignment can cause a temporary processing blackout and violate delay requirements; avoiding it requires ordering/multi-controller procedure. | Add a migration-blackout interval or a delayed-service penalty to Tier-1 and measure p95 impact; otherwise our agent can look better than a real deployment. |
| FractionalLB 2024 | Fractional switch migration can reduce synchronization cost versus time-sharing under overload. | Fractional migration is a reasonable ablation, but binary migration should remain the primary action for comparison with B0–B6. |
| PyTorch issue #210121 (open) | On macOS arm64 CPU, `nn.LSTM` with batch size 1 under `no_grad` can fail with `RuntimeError: could not create a primitive` in PyTorch 2.16; the report identifies a oneDNN LSTM kernel issue and notes `mkldnn` disabled as a workaround. | Our local `LSTMCell` rollout is a valid workaround. Record the PyTorch issue and pin/verify the dependency in the thesis environment. |

## What this means for our current project

1. **Our reproducibility bug was expected.** Henderson et al. explicitly warn that environment non-determinism and RL variance make comparisons hard. We verified that identical B5 commands produced different results until we seeded Torch initialization, replay sampling, and epsilon sampling. That fix is a prerequisite for any result.
2. **Our no-op collapse is a training/evaluation symptom, not proof that the algorithm is useless.** After deterministic seeding, a 3-episode seed could still collapse to action 0, while 10 episodes escaped and reached Jain ~0.96–0.98. We must define a minimum training budget and report learning curves, not evaluate one short run.
3. **Action masking is necessary but not sufficient.** The literature justifies masking; our remaining structural risk is that the action table is state-dependent and the observation omits candidate switch loads/identities. That is a partial-observability/action-semantics problem, not a hyperparameter problem.
4. **B5's forecast is not automatically a policy benefit.** DRQN work shows recurrence in the policy can integrate history; our B5 puts recurrence only in the load forecaster. We should compare: B4 stacked-window DQN, B5 forecast→DQN, and a recurrent-policy DQN ablation.
5. **Our simulator is currently a relative-signal model, not a fidelity model.** High-fidelity switch work and Mininet-WiFi fidelity work say absolute latency/throughput depends on implementation details. Use Tier-1 for relative policy comparisons; require Tier-2 before claiming deployment-like latency.
6. **Migration blackout is a missing physical effect.** BalCon and the 2024 blackout model both show that moving a switch can temporarily interrupt control processing. Our current `migration_cost` captures work/cost but not a blackout delay; this can make migration look better than it is in a real controller.
7. **Vehicle count is a regime variable, not a bug by itself.** The density sweep showed 25/50 vehicles have no-op already optimal, 100 vehicles gives a learnable gap, 150 is unstable, and 300 is saturated. The literature's reproducibility warning implies we should pre-register scenarios and report the full matrix rather than selecting one favorable density.

## Suggested next steps

1. Keep deterministic seeds and run the fixed 100-vehicle pilot across at least 10 training seeds and several evaluation seeds; report mean, spread, and confidence intervals.
2. Add a recurrent-policy ablation (DRQN-style LSTM encoder) and compare it with B4 stacked windows and B5 forecast→DQN. This directly tests the partial-observability claim from Hausknecht & Stone.
3. Add candidate-switch context (or a stable action-to-switch mapping) to the observation/action contract, then rerun the same seed matrix. Measure action-table churn before and after.
4. Add a migration-blackout penalty/state: during a small interval after migration, source or target controller serves at reduced rate; report p95 and overload during blackout.
5. Add one SUMO/LuST-style trace-backed scenario alongside the synthetic ring; label synthetic and trace-backed results separately.
6. Build the Tier-2 Mininet-WiFi + Ryu fidelity vignette with the same action set and metrics, and report a fidelity indicator instead of only a screenshot.
7. Document the PyTorch 2.16 LSTM bug and the LSTMCell fallback in the methodology/environment section, with the dependency version.

## Sources

- Henderson et al. 2018, *Deep Reinforcement Learning That Matters*: https://doi.org/10.1609/aaai.v32i1.11694
- Huang & Ontañón 2022, *A Closer Look at Invalid Action Masking in Policy Gradient Algorithms*: https://doi.org/10.32473/flairs.v35i.130584
- Hausknecht & Stone 2015, *Deep Recurrent Q-Learning for Partially Observable MDPs*: https://doi.org/10.48550/arxiv.1507.06527
- Mininet-WiFi / ns-3 evaluation 2016: https://doi.org/10.1109/atnac.2016.7878816
- High-fidelity switch models for SDN emulation 2013: https://doi.org/10.1145/2491185.2491188
- Luxembourg SUMO Traffic (LuST) 2015: https://doi.org/10.1109/vnc.2015.7385539
- Trace-based wireless experimentation 2019: https://doi.org/10.1109/wimob.2019.8923120
- BalCon dynamic switch migration 2019: https://doi.org/10.1109/jsac.2019.2894237
- Migration blackout model 2024: https://doi.org/10.23919/transcom.2024ebp3044
- FractionalLB 2024: https://doi.org/10.1109/lnet.2024.3357089
- PyTorch issue #210121: https://github.com/pytorch/pytorch/issues/210121
