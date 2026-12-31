#!/usr/bin/env python3
"""Train/evaluate B4 DQN on a trace-backed LuST environment."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from dqn import DQNAgent, DQNConfig, observation_vector
from trace_env import TraceSDVNEnv


def train_one(seed, loads, episodes, target_util):
    env = TraceSDVNEnv(loads, target_util=target_util, seed=seed)
    obs = env.reset()
    agent = DQNAgent(observation_vector(obs).shape[0], env.action_dim(), DQNConfig(seed=seed))
    for episode in range(episodes):
        obs = env.reset(reseed=False)
        state = observation_vector(obs)
        done = False
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            next_state = observation_vector(next_obs)
            agent.remember(state, action, reward, next_state, float(done), next_obs["action_mask"])
            agent.train_step()
            obs, state = next_obs, next_state
    return agent


def evaluate(agent, loads, target_util, eval_seeds):
    rows = []
    for seed in eval_seeds:
        env = TraceSDVNEnv(loads, target_util=target_util, seed=seed)
        obs = env.reset()
        state = observation_vector(obs)
        done = False
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=False)
            next_obs, reward, done, _ = env.step(action)
            obs = next_obs
            state = observation_vector(obs)
        rows.append({"eval_seed": seed, **env.metrics()})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loads", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--train-seeds", default="0,1,2,3,4")
    ap.add_argument("--eval-seeds", default="100,101,102,103,104")
    ap.add_argument("--episodes", type=int, default=50)
    ap.add_argument("--target-util", type=float, default=0.95)
    ap.add_argument("--checkpoint", default=None)
    args = ap.parse_args()
    train_seeds = [int(x) for x in args.train_seeds.split(",")]
    eval_seeds = [int(x) for x in args.eval_seeds.split(",")]
    rows = []
    for seed in train_seeds:
        agent = train_one(seed, args.loads, args.episodes, args.target_util)
        if args.checkpoint and seed == train_seeds[0]:
            agent.save(args.checkpoint)
        for r in evaluate(agent, args.loads, args.target_util, eval_seeds):
            rows.append({"policy": "B4_dqn", "train_seed": seed, **r})
    keys = ["jain_mean", "queue_jain_mean", "migrations", "migration_cost",
            "overload_tick_fraction", "max_controller_load_ratio_mean"]
    summary = {}
    for k in keys:
        by = {}
        for r in rows:
            by.setdefault(r["train_seed"], []).append(float(r[k]))
        vals = np.array([np.mean(v) for v in by.values()])
        summary[k] = {"mean": float(vals.mean()),
                      "std": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0}
    out = {"loads": args.loads, "train_seeds": train_seeds, "eval_seeds": eval_seeds,
           "episodes": args.episodes, "target_util": args.target_util,
           "rows": rows, "summary": summary}
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
