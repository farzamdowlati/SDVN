#!/usr/bin/env python3
"""Bounded matched-action-space test: B4 with full RSU action set on LuST 08:00."""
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

ap = argparse.ArgumentParser()
ap.add_argument("--loads", required=True)
ap.add_argument("--output", required=True)
ap.add_argument("--train-seeds", default="0,1,2,3,4")
ap.add_argument("--eval-seeds", default="100,101,102,103,104")
ap.add_argument("--episodes", type=int, default=50)
args = ap.parse_args()
train_seeds = [int(x) for x in args.train_seeds.split(",")]
eval_seeds = [int(x) for x in args.eval_seeds.split(",")]


def make_env(seed):
    env = TraceSDVNEnv(args.loads, target_util=0.95, seed=seed)
    env.cfg.full_action_set = True
    return env


def train(seed):
    env = make_env(seed)
    obs = env.reset()
    agent = DQNAgent(observation_vector(obs).shape[0], env.action_dim(), DQNConfig(seed=seed))
    for _ in range(args.episodes):
        obs = env.reset(reseed=False)
        state = observation_vector(obs)
        done = False
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            agent.remember(state, action, reward, observation_vector(next_obs),
                           float(done), next_obs["action_mask"])
            agent.train_step()
            obs, state = next_obs, observation_vector(next_obs)
    return agent


def evaluate(agent, seed):
    env = make_env(seed)
    obs = env.reset(); done = False
    while not done:
        a = agent.select_action(observation_vector(obs), obs["action_mask"], explore=False)
        obs, _, done, _ = env.step(a)
    return env.metrics()


if __name__ == "__main__":
    rows = []
    for ts in train_seeds:
        agent = train(ts)
        for es in eval_seeds:
            m = evaluate(agent, es)
            rows.append({"train_seed": ts, "eval_seed": es, **{k: float(m[k]) for k in
                ("jain_mean", "queue_jain_mean", "served_fraction", "queue_remaining",
                 "migrations", "migration_cost", "overload_tick_fraction",
                 "packet_loss_rate")}})
    by = {}
    for r in rows:
        by.setdefault(r["train_seed"], []).append(r)
    keys = ["jain_mean", "queue_jain_mean", "served_fraction", "queue_remaining",
            "migrations", "migration_cost", "overload_tick_fraction", "packet_loss_rate"]
    summary = {k: {"mean": float(np.mean([np.mean([x[k] for x in v]) for v in by.values()])),
                   "std": float(np.std([np.mean([x[k] for x in v]) for v in by.values()], ddof=1))}
               for k in keys}
    out = {"loads": args.loads, "action_set": "full_R", "episodes": args.episodes,
           "train_seeds": train_seeds, "eval_seeds": eval_seeds,
           "summary": summary, "rows": rows}
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
