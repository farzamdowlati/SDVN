---
title: "Sonnet-5.5 confirmation after corrected sweep"
date: 2026-12-29
tags: [thesis, advisor, code-review, sdvn]
model: claude-sonnet-5-5
reasoning_effort: high
---

# Sonnet-5.5 confirmation after corrected sweep

## 1. Are the blocking issues resolved?

**Mostly yes at the code level, but the conclusions don't follow yet.** The diff correctly implements handover attribution, the separate RNG streams, the cached action table, the service-credit blackout (with a test), and the queue order. The fixes also introduced problems that undermine the headline claims, listed below.

## 2. Remaining bugs and misleading claims

**Blocking before any claim is made**

1. **The Jain metric cannot see blackout or utilization.** `jain` is computed on `lam`, the offered load, and blackout only affects service. Jain is also scale-invariant, so B1 gets 0.965 in all 15 cells by construction. "Blackout up to 1000 ms does not change the ranking" is therefore vacuous for Jain. Only the queue-based overload columns can carry that claim.
2. **The metric penalizes migration by construction.** `pending_migration_load` is added into `lam`, so B2 (about 42 migrations) and B4 (about 39) get worse Jain just for migrating. The B1 win partly reflects that B1 migrates twice, and it depends entirely on how the migration cost is scaled against `mu`. You need a sensitivity sweep on that scale, or a Jain computed excluding migration load alongside this one.
3. **B0 (static) is missing from the results.** Without it, you can't tell whether B1's 0.965 is better than doing nothing. If B0 is about 0.96, the finding is "no headroom in this environment," not "DQN loses to greedy." That is a different thesis claim.
4. **The hot-controller redefinition may handicap B4.** `_candidate_*` now picks the hot controller by `self.queue`. At utilization below 1, queues are often near zero, so `argmax` ties resolve to controller 0 and the action table is degenerate. The metric is load-based, the action table is queue-based, and B1's objective is load-based. You aligned B2 to the table when you should have asked whether the table is right. Check how often the table's hot controller differs from the load-hot controller.
5. **Verify that DQN training episodes differ.** `reset()` now re-seeds all streams from `c.seed`. If `train_one` calls `reset()` repeatedly on one env without changing the seed, all 50 training episodes are identical, and B4 overfits one trajectory. Confirm this. Also check whether anything else still uses `self.rng`, which is now aliased to `rng_policy`. Hotspot movement or DQN exploration sharing that stream would break common random numbers.

**Report wording**

6. "B1 strongest in every cell" is not supported at 0.74/1000 ms (B2 0.963 vs B1 0.965), and the table shows no CIs. B4's non-monotone blackout trend (0.927, 0.954, 0.943, 0.937, 0.956) is training-seed noise, which 5 seeds can't resolve.
7. At tick = 1 s, a 1000 ms blackout costs one tick of service on one controller, out of 200 ticks. The grid barely probes the regime. Either extend it (multi-second blackouts or a finer tick) or say the tested range is mild.
8. The report calls the metric "load/capacity-based," but the code computes Jain on raw `lam`. Those are equivalent only because `mu` is homogeneous across controllers. Also, `realized_utilization` includes policy-dependent migration load, so report it per policy.
9. Mean response time excludes dropped requests, which biases it toward policies that drop more. Report it next to the loss rate.

**Tests**

Only the blackout fix has a regression test. Add tests for handover attribution, reset determinism, the stale action table, and the migration-load injection. Also check `reset()` ordering: `mu` is computed from `rsu_weight.mean()` before the weights are rebuilt.

## 3. Single next task

**Rebuild the oracle and B0 on the corrected env.** This is the headroom check, and it should use a queue- or latency-based metric and a migration-cost-free Jain as well as the current one. Run the reseed check from item 5 first, since it takes minutes and could invalidate B4. Until the oracle and B0 exist, "negative result" and "regime map" are not yet claims you can defend.
