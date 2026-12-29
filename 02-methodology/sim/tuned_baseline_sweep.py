#!/usr/bin/env python3
"""Tuned baseline sweep: threshold/hysteresis/migration-budget Pareto frontier."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import defaultdict

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from baselines import BASELINES, GreedyBudgetPolicy, ThresholdPolicy
from sdvn_env import Config, SDVNEnv


def run_policy(policy_factory, env_config: dict, seed: int) -> dict:
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    policy = policy_factory()
    done = False
    while not done:
        action = policy(env, obs)
        obs, _, done, _ = env.step(action)
    metrics = env.metrics()
    metrics["reward_sum"] = float(env.reward_sum)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vehicles", type=int, default=250)
    parser.add_argument("--mu", type=float, default=45.0)
    parser.add_argument("--ticks", type=int, default=200)
    parser.add_argument("--hotspot", type=float, default=5.0)
    parser.add_argument("--eval-seeds", default="100,101,102")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    env_config = {"ticks": args.ticks, "vehicles": args.vehicles, "K": 3, "R": 15,
                  "mu_override": args.mu, "hotspot_mult": args.hotspot}
    eval_seeds = [int(x) for x in args.eval_seeds.split(",") if x.strip()]
    policies = []
    for name, fn in BASELINES.items():
        policies.append((name, {}, lambda f=fn: f))
    for budget in [1, 2, 4, 8, 16, 32, 64]:
        policies.append((f"B1_greedy_budget{budget}", {"max_migrations": budget},
                         lambda b=budget: GreedyBudgetPolicy(b)))
    for threshold in [0.5, 0.75, 1.0, 1.25, 1.5]:
        for headroom in [0.25, 0.5, 0.75]:
            for hysteresis in [0.0, 0.25, 0.5]:
                name = f"B2_t{threshold}_h{headroom}_g{hysteresis}"
                policies.append((name, {"threshold_mult": threshold, "headroom": headroom,
                                        "hysteresis": hysteresis},
                                 lambda t=threshold, h=headroom, g=hysteresis:
                                 ThresholdPolicy(t, h, g)))
    rows = []
    for name, params, factory in policies:
        for seed in eval_seeds:
            metrics = run_policy(factory, env_config, seed)
            rows.append({"policy": name, "params": params, "seed": seed, **metrics})
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["policy"]].append(row)
    summary = {}
    for name, group in grouped.items():
        summary[name] = {
            "params": group[0]["params"],
            "jain_mean": float(np.mean([r["jain_mean"] for r in group])),
            "overload_ticks": float(np.mean([r["overload_ticks"] for r in group])),
            "p95_latency": float(np.mean([r["p95_latency"] for r in group])),
            "migrations": float(np.mean([r["migrations"] for r in group])),
            "migration_cost": float(np.mean([r["migration_cost"] for r in group])),
            "remigrations": float(np.mean([r["remigrations"] for r in group])),
            "packet_loss_rate": float(np.mean([r["packet_loss_rate"] for r in group])),
        }
    # Pareto frontier on (Jain high, migrations low)
    names = list(summary)
    frontier = []
    for name in names:
        a = summary[name]
        dominated = False
        for other in names:
            if other == name:
                continue
            b = summary[other]
            if (b["jain_mean"] >= a["jain_mean"] and b["migrations"] <= a["migrations"]
                    and (b["jain_mean"] > a["jain_mean"] or b["migrations"] < a["migrations"])):
                dominated = True
                break
        if not dominated:
            frontier.append(name)
    pathlib.Path(args.output).write_text(json.dumps({
        "config": env_config,
        "eval_seeds": eval_seeds,
        "rows": rows,
        "summary": summary,
        "pareto_frontier_jain_migrations": sorted(frontier),
    }, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.output} ({len(rows)} rows, frontier {len(frontier)})")
    for name in sorted(frontier, key=lambda n: (-summary[n]["jain_mean"], summary[n]["migrations"])):
        s = summary[name]
        print(name, "jain=%.3f mig=%.1f overload_ticks=%.1f" %
              (s["jain_mean"], s["migrations"], s["overload_ticks"]))


if __name__ == "__main__":
    main()
