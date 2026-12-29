#!/usr/bin/env python3
"""Synthetic realism ablations: moving hotspot, time features, platoon mobility."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import defaultdict

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from baselines import BASELINES, GreedyBudgetPolicy
from dqn import DQNConfig
from sdvn_env import Config, SDVNEnv
from train_dqn import evaluate_dqn, train_one


def run_policy(policy_factory, env_config: dict, seed: int) -> dict:
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    policy = policy_factory()
    done = False
    while not done:
        action = policy(env, obs)
        obs, _, done, _ = env.step(action)
    return env.metrics()


def evaluate_policy_fn(fn, env_config: dict, eval_seeds: list[int]):
    return [{"seed": seed, **run_policy(fn, env_config, seed)} for seed in eval_seeds]


def mean_metrics(rows, keys):
    out = {}
    for k in keys:
        vals = np.array([float(r[k]) for r in rows], dtype=float)
        out[k] = {"mean": float(vals.mean()),
                  "std": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0}
    out["n_runs"] = len(rows)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-seeds", default="0,1,2")
    parser.add_argument("--eval-seeds", default="100,101,102")
    parser.add_argument("--episodes", type=int, default=50)
    parser.add_argument("--ticks", type=int, default=200)
    parser.add_argument("--vehicles", type=int, default=250)
    parser.add_argument("--mu", type=float, default=45.0)
    parser.add_argument("--hotspot", type=float, default=5.0)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    train_seeds = [int(x) for x in args.train_seeds.split(",") if x.strip()]
    eval_seeds = [int(x) for x in args.eval_seeds.split(",") if x.strip()]
    base_config = {"ticks": args.ticks, "vehicles": args.vehicles, "K": 3, "R": 15,
                   "mu_override": args.mu, "hotspot_mult": args.hotspot}
    conditions = {
        "base": {},
        "moving_hotspot": {"moving_hotspot": True, "hotspot_move_every": 25},
        "moving_hotspot_time_features": {"moving_hotspot": True, "hotspot_move_every": 25,
                                         "time_features": True, "phase_period": 200},
        "platoon": {"platoon_corr": 1.0, "platoon_size": 5, "platoon_spread": 25.0},
    }
    keys = ["jain_mean", "p95_latency", "packet_loss_rate", "overload_ticks",
            "migrations", "migration_cost", "remigrations", "handover_fano",
            "handover_per_tick_mean", "handover_storm_ticks", "handover_storm_imbalance_mean"]
    out = {"base_config": base_config, "train_seeds": train_seeds,
           "eval_seeds": eval_seeds, "episodes": args.episodes, "conditions": {}}
    for cname, extra in conditions.items():
        env_config = {**base_config, **extra}
        rows = []
        # classical baselines
        for pname in ["B0_static", "B1_greedy", "B2_threshold"]:
            for r in evaluate_policy_fn(lambda f=BASELINES[pname]: f, env_config, eval_seeds):
                rows.append({"policy": pname, "train_seed": None, **r})
        for r in evaluate_policy_fn(lambda: GreedyBudgetPolicy(2), env_config, eval_seeds):
            rows.append({"policy": "B1_greedy_budget2", "train_seed": None, **r})
        # B4 DQN
        for seed in train_seeds:
            history, agent = train_one(seed, env_config, args.episodes, DQNConfig(seed=seed), None)
            for r in evaluate_dqn(agent, env_config, eval_seeds):
                rows.append({"policy": "B4_dqn", "train_seed": seed, **r})
        grouped = defaultdict(list)
        for r in rows:
            grouped[r["policy"]].append(r)
        summary = {p: mean_metrics(rs, keys) for p, rs in grouped.items()}
        out["conditions"][cname] = {"config": extra, "rows": rows, "summary": summary}
        print("\nCONDITION", cname)
        for p in ["B0_static", "B1_greedy", "B1_greedy_budget2", "B2_threshold", "B4_dqn"]:
            s = summary[p]
            print(p, "jain %.3f mig %.1f overload %.1f fano %.2f storm %.1f" %
                  (s["jain_mean"]["mean"], s["migrations"]["mean"], s["overload_ticks"]["mean"],
                   s["handover_fano"]["mean"], s["handover_storm_ticks"]["mean"]))
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
