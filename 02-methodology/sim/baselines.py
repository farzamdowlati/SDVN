"""Baselines B0-B3 for the SDVN tick environment (spec: 02-methodology/env-spec-2026-09-19.md).

Every baseline is a pure function of the environment's *reachable* state, so the
same policy object can be ported to the Mininet-WiFi + Ryu vignette (tier 2).

    B0  static:      never migrate (lower bound)
    B1  greedy:      at every slot, move the most-loaded switch off the most-loaded
                     controller when that strictly lowers the load spread (cost-blind)
    B2  threshold:   migrate only when a controller's queue exceeds `cap` and the
                     least-loaded neighbour has headroom; respects the cooldown
                     (reactive family: EASM / Marwein-class)
    B3  random:      uniform random legal migration (sanity control)

B4 (memoryless DQN), B5 (recurrent DQN) and B6 (Marwein-style hierarchical) are
not in this file: B4/B5 need the agent module, B6 is an analytical re-implementation.
"""
from __future__ import annotations

import numpy as np

from sdvn_env import SDVNEnv


def b0_static(env: SDVNEnv, obs) -> int:
    return 0


def b1_greedy(env: SDVNEnv, obs) -> int:
    """Least-loaded-first on estimated per-switch load (includes hotspot weight)."""
    c = env.cfg
    if env.t < c.window:
        return 0
    switch_load = np.array([env._rsu_load_est(r) for r in range(c.R)], dtype=float)
    load = np.bincount(env.last_ctrl, weights=switch_load, minlength=c.K)
    if load.max() - load.min() < 1e-9:
        return 0
    best, best_gain = 0, 0.0
    for action, migration in enumerate(obs["action_map"]):
        if action == 0 or migration is None or not obs["action_mask"][action]:
            continue
        s, j = migration
        before = load.max() - load.min()
        trial = load.copy()
        moved = switch_load[s]
        trial[env.last_ctrl[s]] -= moved
        trial[j] += moved
        gain = before - (trial.max() - trial.min())
        if gain > best_gain:
            best, best_gain = action, gain
    return best


def b2_threshold(env: SDVNEnv, obs, headroom: float = 0.5) -> int:
    """Reactive threshold migration with cooldown (classical LB family)."""
    c = env.cfg
    load = env.queue
    hot = np.flatnonzero(load > c.capacity)
    if hot.size == 0:
        return 0
    i = int(hot[np.argmax(load[hot])])
    cool = np.flatnonzero(load < headroom * c.capacity)
    if cool.size == 0:
        return 0
    j_target = int(cool[np.argmin(load[cool])])
    best = 0
    for action, migration in enumerate(obs["action_map"]):
        if action == 0 or migration is None or not obs["action_mask"][action]:
            continue
        s, j = migration
        if env.last_ctrl[s] == i and j == j_target:
            best = action
            break
    return best


def b3_random(env: SDVNEnv, obs) -> int:
    valid = np.flatnonzero(obs["action_mask"])
    valid = valid[valid != 0]
    if not len(valid):
        return 0
    return int(valid[int(env.rng.integers(0, len(valid)))])


def b6_marwein(env: SDVNEnv, obs) -> int:
    """Marwein-style hierarchical policy-logic port.

    Local stage: a controller triggers only when its queue exceeds capacity.
    Global stage: the main controller chooses the candidate switch migration
    that minimizes the maximum controller offered load. This is a labeled
    port of the paper's hierarchical RSU/controller policy logic, not an exact
    reproduction of its analytical/MATLAB model.
    """
    c = env.cfg
    if env.t < c.window:
        return 0
    if env.queue.max() <= c.capacity:
        return 0
    switch_load = np.array([env._rsu_load_est(r) for r in range(c.R)], dtype=float)
    load = np.bincount(env.last_ctrl, weights=switch_load, minlength=c.K)
    current_max = float(load.max())
    best, best_max = 0, current_max
    for action, migration in enumerate(obs["action_map"]):
        if action == 0 or migration is None or not obs["action_mask"][action]:
            continue
        s, j = migration
        trial = load.copy()
        moved = switch_load[s]
        trial[env.last_ctrl[s]] -= moved
        trial[j] += moved
        trial_max = float(trial.max())
        if trial_max < best_max - 1e-9:
            best, best_max = action, trial_max
    return best


class ThresholdPolicy:
    """Parameterized B2 family with threshold, target headroom, hysteresis, budget."""

    def __init__(self, threshold_mult: float = 1.0, headroom: float = 0.5,
                 hysteresis: float = 0.0, max_migrations: int | None = None):
        self.threshold_mult = float(threshold_mult)
        self.headroom = float(headroom)
        self.hysteresis = float(hysteresis)
        self.max_migrations = max_migrations
        self.migrations = 0

    def __call__(self, env: SDVNEnv, obs) -> int:
        c = env.cfg
        if self.max_migrations is not None and self.migrations >= self.max_migrations:
            return 0
        load = env.queue
        hot = np.flatnonzero(load > self.threshold_mult * c.capacity)
        if hot.size == 0:
            return 0
        i = int(hot[np.argmax(load[hot])])
        cool = np.flatnonzero(load < self.headroom * c.capacity)
        if cool.size == 0:
            return 0
        j_target = int(cool[np.argmin(load[cool])])
        if load[i] - load[j_target] < self.hysteresis * c.capacity:
            return 0
        for action, migration in enumerate(obs["action_map"]):
            if action == 0 or migration is None or not obs["action_mask"][action]:
                continue
            s, j = migration
            if env.last_ctrl[s] == i and j == j_target:
                self.migrations += 1
                return action
        return 0


class GreedyBudgetPolicy:
    """B1 greedy capped by a per-episode migration budget."""

    def __init__(self, max_migrations: int):
        self.max_migrations = int(max_migrations)
        self.migrations = 0

    def __call__(self, env: SDVNEnv, obs) -> int:
        if self.migrations >= self.max_migrations:
            return 0
        action = b1_greedy(env, obs)
        if action:
            self.migrations += 1
        return action


BASELINES = {"B0_static": b0_static, "B1_greedy": b1_greedy,
             "B2_threshold": b2_threshold, "B3_random": b3_random,
             "B6_marwein": b6_marwein}
