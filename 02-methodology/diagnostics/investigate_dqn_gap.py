#!/usr/bin/env python3
"""Diagnostics for why DQN/LSTM trails classical policies. Read-only probes."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from baselines import BASELINES
from experiment_runner import run_once
from sdvn_env import Config, SDVNEnv


def action_churn(vehicles: int, ticks: int, mu: float, hotspot: float, seed: int = 0) -> dict:
    env = SDVNEnv(Config(ticks=ticks, vehicles=vehicles, K=3, R=15, mu_override=mu,
                         hotspot_mult=hotspot, seed=seed))
    obs = env.reset()
    previous = env._action_table()
    changed_slots = 0
    switch_changed = 0
    transitions = 0
    while True:
        action = BASELINES["B0_static"](env, obs)
        obs, _, done, _ = env.step(action)
        current = env._action_table()
        changed_slots += sum(a != b for a, b in zip(previous, current))
        switch_changed += sum(
            (a is not None and b is not None and a[0] != b[0])
            or ((a is None) != (b is None))
            for a, b in zip(previous, current)
        )
        transitions += 1
        previous = current
        if done:
            break
    return {
        "vehicles": vehicles,
        "transitions": transitions,
        "mean_changed_slots_per_tick": changed_slots / transitions,
        "mean_switch_changes_per_tick": switch_changed / transitions,
    }


def feature_stats(vehicles: int, ticks: int, mu: float, hotspot: float, seed: int = 0) -> dict:
    env = SDVNEnv(Config(ticks=ticks, vehicles=vehicles, K=3, R=15, mu_override=mu,
                         hotspot_mult=hotspot, seed=seed))
    obs = env.reset()
    values = []
    rewards = []
    while True:
        action = BASELINES["B0_static"](env, obs)
        values.append(env._features().copy())
        obs, reward, done, _ = env.step(action)
        rewards.append(reward)
        if done:
            break
    arr = np.stack(values)  # [T, K, F]
    names = list(env.OBS_FIELDS)
    stats = {}
    for i, name in enumerate(names):
        x = arr[:, :, i].ravel()
        stats[name] = {
            "min": float(x.min()),
            "p50": float(np.percentile(x, 50)),
            "p95": float(np.percentile(x, 95)),
            "max": float(x.max()),
            "nonzero_frac": float((x != 0).mean()),
        }
    return {"vehicles": vehicles, "rewards": {"min": min(rewards), "mean": float(np.mean(rewards)),
            "p05": float(np.percentile(rewards, 5)), "max": max(rewards)}, "features": stats}


def density_sweep(ticks: int, hotspot: float) -> list[dict]:
    rows = []
    for vehicles in [25, 50, 100, 150, 200, 300, 500]:
        for mu_label, mu in [("fixed45", 45.0), ("derived", 0.0)]:
            for policy in ["B0_static", "B1_greedy", "B2_threshold", "B3_random"]:
                cfg = {"ticks": ticks, "vehicles": vehicles, "K": 3, "R": 15,
                       "hotspot_mult": hotspot, "handover_burst": 3.0, "overload_tau": 2}
                if mu:
                    cfg["mu_override"] = mu
                r = run_once(policy, cfg, 0)
                rows.append({"vehicles": vehicles, "mu_mode": mu_label, "policy": policy,
                             **{k: r[k] for k in ["jain_mean", "p95_latency", "packet_loss_rate",
                                                   "overload_events", "migrations", "migration_cost"]}})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--ticks", type=int, default=120)
    args = parser.parse_args()
    result = {
        "action_churn": [action_churn(v, args.ticks, 45.0, 5.0) for v in [25, 50, 100, 150, 200]],
        "feature_stats": feature_stats(150, args.ticks, 45.0, 5.0),
        "density_sweep": density_sweep(args.ticks, 5.0),
    }
    pathlib.Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
