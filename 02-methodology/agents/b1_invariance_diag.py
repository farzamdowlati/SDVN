#!/usr/bin/env python3
"""Diagnose why B1 budget-2 load Jain is invariant across blackout settings."""
from __future__ import annotations

import json
import pathlib
import sys
from collections import defaultdict

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from baselines import GreedyBudgetPolicy
from sdvn_env import Config, SDVNEnv

CELLS = [(u, b) for u in [0.74, 0.85, 0.95] for b in [0.0, 10.0, 32.0, 100.0, 1000.0]]
SEEDS = [100, 101, 102, 103, 104]


def run_cell(util, bms, seed):
    cfg = {"ticks": 200, "vehicles": 250, "K": 3, "R": 15, "hotspot_mult": 5.0,
           "target_util": util, "mu_override": 0.0, "migration_blackout_ms": bms,
           "blackout_service_mult": 0.5}
    env = SDVNEnv(Config(**cfg, seed=seed))
    obs = env.reset()
    pol = GreedyBudgetPolicy(2)
    events = []
    blocked_after_budget = 0
    done = False
    while not done:
        before_m = env.migrations
        before_cost = env.migration_cost
        action = pol(env, obs)
        mig = None
        if action and action in range(len(obs["action_map"])):
            mig = obs["action_map"][action]
        next_obs, _, done, info = env.step(action)
        if action and env.migrations == before_m:
            blocked_after_budget += 1
        if env.migrations > before_m:
            events.append({"tick": env.t, "switch": mig[0], "target": mig[1],
                           "cost": float(env.migration_cost - before_cost)})
        obs = next_obs
    m = env.metrics()
    return {
        "seed": seed,
        "events": events,
        "migrations": m["migrations"],
        "blocked_after_budget": blocked_after_budget,
        "migration_cost": m["migration_cost"],
        "load_jain_incl_migration": m["jain_mean"],
        "load_jain_excl_migration": m["jain_load_excl_migration_mean"],
        "queue_jain": m["queue_jain_mean"],
        "realized_utilization": m["realized_utilization"],
        "overload_tick_fraction": m["overload_tick_fraction"],
        "max_load_ratio": m["max_controller_load_ratio_mean"],
        "blackout_exposure_ms": m["blackout_exposure_ms"],
    }


def main():
    out = {"cells": {}}
    for util in [0.74, 0.85, 0.95]:
        base_events = None
        for bms in [0.0, 10.0, 32.0, 100.0, 1000.0]:
            rows = [run_cell(util, bms, s) for s in SEEDS]
            # event traces are identical across blackout for same util/seed?
            ev = [[e["tick"] for e in r["events"]] + [e["switch"] for e in r["events"]]
                  + [e["target"] for e in r["events"]] for r in rows]
            if base_events is None:
                base_events = ev
            same_as_zero = all(ev[i] == base_events[i] for i in range(len(SEEDS)))
            def mean_ci(key):
                v = np.array([r[key] for r in rows], dtype=float)
                return {"mean": float(v.mean()),
                        "ci95": float(1.96 * v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else 0.0}
            cell = {k: mean_ci(k) for k in ["migrations", "blocked_after_budget", "migration_cost",
                                             "load_jain_incl_migration", "load_jain_excl_migration",
                                             "queue_jain", "realized_utilization",
                                             "overload_tick_fraction", "max_load_ratio",
                                             "blackout_exposure_ms"]}
            cell["same_events_as_blackout_zero"] = same_as_zero
            out["cells"][f"{util}|{bms:g}"] = cell
            print(f"util={util} blackout={bms:g} "
                  f"events_same={same_as_zero} "
                  f"mig={cell['migrations']['mean']:.1f} "
                  f"cost={cell['migration_cost']['mean']:.2f} "
                  f"loadExcl={cell['load_jain_excl_migration']['mean']:.3f} "
                  f"loadIncl={cell['load_jain_incl_migration']['mean']:.3f} "
                  f"queueJain={cell['queue_jain']['mean']:.3f} "
                  f"ovfrac={cell['overload_tick_fraction']['mean']:.3f} "
                  f"maxratio={cell['max_load_ratio']['mean']:.3f}")
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
