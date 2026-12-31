#!/usr/bin/env python3
"""Run B4 with top-3 RSU load features appended (observation bottleneck test)."""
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
ap.add_argument("--episodes", type=int, default=500)
ap.add_argument("--checkpoint", default=None)
args = ap.parse_args()


def augment(env, obs):
    cand = [m[0] for a, m in enumerate(obs["action_map"]) if a and m is not None]
    uniq = list(dict.fromkeys(cand))[:3]
    loads = [env._rsu_load_est(r) / max(env.cfg.mu, 1e-9) for r in uniq]
    loads += [0.0] * (3 - len(loads))
    o = dict(obs)
    o["flat_norm"] = np.concatenate(
        [np.asarray(obs["flat_norm"], dtype=np.float32), np.asarray(loads, dtype=np.float32)]
    )
    return o


def train():
    env = TraceSDVNEnv(args.loads, target_util=0.95, seed=0)
    obs = augment(env, env.reset())
    agent = DQNAgent(observation_vector(obs).shape[0], env.action_dim(), DQNConfig(seed=0))
    for _ in range(args.episodes):
        obs = augment(env, env.reset(reseed=False))
        state = observation_vector(obs)
        done = False
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            next_obs = augment(env, next_obs)
            next_state = observation_vector(next_obs)
            agent.remember(state, action, reward, next_state, float(done), next_obs["action_mask"])
            agent.train_step()
            obs, state = next_obs, next_state
    return agent


def evaluate(agent):
    rows = []
    for seed in (100, 101, 102, 103, 104):
        env = TraceSDVNEnv(args.loads, target_util=0.95, seed=seed)
        obs = augment(env, env.reset())
        done = False
        while not done:
            action = agent.select_action(observation_vector(obs), obs["action_mask"], explore=False)
            obs, _, done, _ = env.step(action)
            obs = augment(env, obs)
        rows.append({"seed": seed, **env.metrics()})
    keys = ("jain_mean", "queue_jain_mean", "served_fraction", "migrations",
            "migration_cost", "overload_tick_fraction")
    return rows, {k: float(np.mean([r[k] for r in rows])) for k in keys}


if __name__ == "__main__":
    agent = train()
    if args.checkpoint:
        agent.save(args.checkpoint)
    rows, summary = evaluate(agent)
    out = {"episodes": args.episodes, "augmented": "top3_rsu_loads",
           "summary": summary, "rows": rows}
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
