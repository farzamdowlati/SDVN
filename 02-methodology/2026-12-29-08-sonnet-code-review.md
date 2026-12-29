---
title: "Sonnet-5.5 code review"
date: 2026-12-29
tags: [thesis, advisor, code-review, sdvn]
model: claude-sonnet-5-5
reasoning_effort: high
---

# Sonnet-5.5 code review

# Review: SDVN switch-migration stress sweep

## Verdict
As written, the sweep cannot support claims about blackout robustness or about DQN vs. B1/B2, and the oracle number is not a usable "headroom" figure. Four of the problems below are structural. Numbers marked "est." are my arithmetic and should be confirmed from your logs.

---

## 1. Bugs and statefulness

1. **Handover bursts ignore migration (`_mobility`).** `new_ctrl = self.rsu_ctrl[target[changed]]` uses the original static ownership, not `self.last_ctrl`. After a migration, the switch's base demand moves, but its handover-registration burst stays on the old controller. `handover_rate` observations are also attributed to the wrong controller. Est. burst load: 250 veh × (13 m/s ÷ 200 m) × 3 ≈ 49 msg/tick, about a third of total load, and this part cannot be rebalanced.
2. **Rolled-in RNG coupling, so no common random numbers.**
   - One `rng` drives init, Poisson arrivals, telemetry dropout, and B3 actions.
   - `SDVNEnv.__init__` calls `reset()`, and `run_policy` calls it again. The "seed" scenario is therefore the second draw. Confirm `evaluate_dqn` does the same, or baselines and DQN are not evaluated on identical initial conditions.
   - Mobility is deterministic after reset, but `rng.poisson` consumes a variable amount of stream depending on λ. Once policies diverge, their arrival noise diverges, so paired comparisons are noisy.
3. **Stale action table with `moving_hotspot=True`.** `step()` calls `_update_hotspot()` and then re-decodes `action` against a freshly built table. The agent chose its action from the previous table, so the slot semantics can change. This is not in the sweep, but it will bite in any non-stationary experiment. Fix by caching the table from `_obs()` and decoding against it.
4. **Migration "cost" is not physical.** `mig_cost_msg` and `mig_cost_sync` appear only in the reward and metrics, never as control-plane load. Migrations are free apart from the blackout, which is itself null (see section 2).

## 2. Blackout mechanism validity

This is the most serious problem for your stress axis.

- **The ms blackout is nearly a no-op.** In `_serve_and_queue`, `service = floor(mu × (1 − frac × 0.5))` with `frac = ms/1000`.
  - With mu ≈ 36–46: 10 ms → mult 0.995 → floor leaves service unchanged. 32 ms → about 1 message lost for one tick. 100 ms → about 2 messages lost for one tick.
  - Queues are tens to hundreds of messages. Any difference across the blackout axis is therefore floor-quantization plus noise.
- **`blackout_exposure_ms` is a tautology.** It equals migrations × ms, so it is not an independent outcome.
- **Wrong physical model.** A state-transfer pause is a full stop for the pause duration, i.e. a loss of `ms/tick_len × mu`, not a 50% capacity cut scaled by the fraction. `blackout_service_mult=0.5` is applied to a sub-tick pause, which makes no sense. The tick length (1 s?) is also never stated.
- **Timing hides it.** B1 budget-2 likely spends both migrations at ticks 1–2 (see section 3), when queues are near empty. Even a real blackout would cost nothing there.
- **Only the target is penalised, and queued requests are not transferred.** State both as assumptions.
- **Test gap.** The blackout tests assert `blackout_ticks > 0` and `exposure > 0`, never that service actually decreased. They also test the tick path, not the ms path you sweep.

## 3. Baseline correctness and fairness

- **B1 is not really greedy.**
  - `load = queue + arrival_ewma` mixes backlog with per-tick rate.
  - `moved = zone_veh × per_vehicle_rate` omits `rsu_weight`. For the hotspot RSUs, which are exactly the candidates, the true move is 5× larger than the model assumes.
  - It returns 0 only while load is exactly equal. At t=0 everything is zero, so it fires at t=1 and t=2 on one or two ticks of EWMA, then goes idle. Budget-2 is effectively an open-loop static repartition at episode start. Verify with `env.trace`.
- **B2 / action-table mismatch.**
  - B2 picks the hot controller by queue, but `_candidate_switches` exposes switches of the controller with the highest estimated load.
  - If those differ, B2 silently returns 0.
  - B2 also fires only after `queue > capacity`, i.e. after overload is already counted. That is reactive by construction, which is acceptable, but then say so.
- **Unequal treatment.**
  - B1 has a budget of 2, B2 has no budget, and DQN has a soft penalty. The migration counts are not matched.
  - DQN gets per-cell training and B2 gets default parameters. `ThresholdPolicy` exists but is not tuned on training seeds.
  - The baselines read ground-truth `env.zone_veh` and per-switch loads. DQN sees only per-controller windows, and its slots carry no per-switch features, so it cannot tell which RSU a slot refers to.
  - Whether DQN or the baselines are favoured depends on which of these dominates, and none of it is controlled.
- **Missing references.** B0 (static) is not in the sweep, so there is no "improvement over doing nothing." Unbudgeted B1 and B3 are also absent.
- **DQN budget.** 50 episodes × 200 ticks is about 10k steps, which is very small. Show learning curves and confirm ε=0 and no checkpoint selection on eval seeds.

## 4. Metrics and aggregation

- **Nominal utilization is wrong (est.).** `mu` is sized from base demand only, so handover bursts are excluded, and service is `floor(mu)`. Realized load ≈ 152 msg/tick vs. 3·mu ≈ 140 at "0.74", so about 1.09 even at the nominal-0.74 setting, and about 1.39 at 0.95. Every cell is saturated in aggregate even under perfect balance. Report `arrivals_total / (K·mu·ticks)` as the real utilization.
- **Jain on queues is a perverse metric.**
  - At low load, integer-noise queues give low Jain. When all queues pin at `4·mu`, Jain → 1.
  - So "fairness improves with utilization" is likely a saturation artifact. The reward also optimizes this, which incentivizes the wrong thing. Use Jain or max of load/capacity instead.
- **`max_controller_util_mean` is mislabeled.** It is `max queue / mu`, which is delay in ticks, not utilization.
- **Latency is censored.** Dropped requests, which are the newest ones (LIFO `pop()`), never enter `response_times`, so p95 is capped near the queue-cap delay. Also, the cap is applied before service, which overcounts drops. Serve first, then cap.
- **Averaging zeros as data.** `lead_time_*` and `handover_storm_*` return 0 when there are no events.
- **Unit mismatch in aggregation.**
  - Baseline units are eval seeds (scenario variance).
  - DQN units are train seeds averaged over the same eval seeds (training variance, with scenario variance cancelled).
  - The CIs measure different things and are not comparable, and DQN's is understated relative to scenario variance.
  - The correct comparison is paired by eval seed, with a hierarchical bootstrap over train seed and eval seed.
- **Sample size and multiplicity.** n=5 percentile bootstrap undercovers, and there is no multiplicity handling across 12 cells × about 11 metrics.

## 5. Oracle

- **It is unconstrained.**
  - It re-partitions arbitrarily every tick, with no cooldown, no top-3 candidate restriction, no migration budget, no cost, and no blackout.
  - It is a loose upper bound no policy in this action space can reach. "% of headroom captured" is therefore uninterpretable.
- **Metric and objective mismatch.**
  - It minimizes max load but reports Jain. Min-max is not max-Jain, so headroom can even go negative.
  - It uses load Jain (offered messages, no bursts), whereas the sweep compares queue Jain. The two are not comparable.
- **Policy-independent, so cells are not independent.**
  - Zone occupancy does not depend on actions, so `oracle` is identical across policies. The oracle numbers depend on utilization and blackout only via B1's trajectory, so the "headroom by blackout" table is meaningless.
  - Only the `cur` side varies, and only for B1 budget-2. You never measure headroom left by B2 or DQN.
- **Exactness.** The B&B itself looks correct (symmetry dedupe, index remap, prune on `≥ best`). The initial bound is poor, since the first leaf puts everything in bin 0. Seed it with LPT. Add a brute-force cross-check test on small n.

## 6. Protocol weaknesses

- **Stationary demand.** Constant speeds on a ring and a fixed hotspot mean zone occupancy is nearly time-invariant. All four hotspot RSUs (5–8) sit on controller 1, which is about 150% loaded statically. The problem is therefore a one-shot static partition, and two migrations probably solve it. This cannot show any advantage from learning or "proactive" behavior. Use `moving_hotspot` and platoon correlation.
- **Episode length and warm-up.** 200 ticks, with queues starting empty, a 30-tick cooldown, and no warm-up discard. The transient dominates.
- **No generalization test.** DQN is trained and evaluated on the same configuration and hotspot placement. Check that train env seeds don't overlap 100–104.
- **Tests do not cover the sweep stack.** There is no test for determinism across `reset()`, paired seeds, B1/B2 behavior, aggregation, or the oracle.

## 7. Fixes, ranked by severity

**Blocking (fix before any claims)**
1. Use `last_ctrl` for handover attribution in `_mobility`, then rerun everything.
2. Redefine utilization. Size `mu` including the expected burst load, or report realized utilization. Drop the floor, or use stochastic or fractional service. Re-pick the 0.74/0.85/0.95 grid so cells straddle 1.0 after balancing.
3. Redesign the blackout. Use full-stop service loss `mu × ms/tick_ms` (or carry fractional capacity across ticks), state the tick duration, and sweep up to ≥1 tick equivalents so the axis has effect. Add a test asserting service is actually reduced. Drop `blackout_exposure_ms` as an outcome.
4. Replace the queue-based Jain with load/capacity-based Jain or max-util. Retrain DQN with the new reward.
5. Redefine B1. Use the correct per-switch load (include `rsu_weight`, use one consistent signal). Don't fire at t≈1. State the budget rationale, and give B1/B2/DQN matched migration counts (or report at matched counts).
6. Rebuild the oracle:
   - same metric as the sweep, optimizing the reported objective;
   - a budget-constrained oracle (≤m moves, cooldown, candidate set) plus a best-static-in-hindsight assignment;
   - run on B0/B1/B2/DQN trajectories alike.

**High**
7. Separate RNG streams (init, arrivals, telemetry, policy) and call reset once. Pre-draw arrivals per seed so all policies see identical noise.
8. Paired analysis by eval seed with a hierarchical bootstrap. Use ≥20–30 eval seeds. Report effect sizes vs. B0 and correct for multiplicity.
9. Tune B2 (`ThresholdPolicy` grid) on training seeds with a budget comparable to DQN's. Align information sets or document the asymmetry.
10. Add B0 and unbudgeted B1 to the sweep.
11. Make migrations physical. Inject `mig_cost_msg` as load on source/target, or drop the cost claims.

**Medium**
12. Non-stationary demand (moving hotspot, platoons), longer episodes, and a warm-up discard.
13. Serve-then-cap queue order. Count drops in the latency metric (e.g. penalty latency or report loss alongside).
14. Rename `max_controller_util_mean`. Replace the zero-when-empty metrics with NaN-aware aggregation.
15. Cache the action table from `_obs()` for decoding.
16. Seed the B&B with LPT, and add the tests listed in section 6.

## What the current data can and can't support
- **Can:** a qualitative statement that a cheap one-shot repartition fixes a static hotspot imbalance in this toy env.
- **Cannot:** any claim about blackout robustness, DQN vs. heuristics under stress, cost-aware migration, or headroom captured. Rerun after fixes 1–6 before drawing conclusions.
