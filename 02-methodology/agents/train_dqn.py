#!/usr/bin/env python3
"""Train/evaluate the B4 masked stacked-frame DQN on the Tier-1 simulator."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import torch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from dqn import DQNAgent, DQNConfig
from sdvn_env import Config, SDVNEnv


def train_one(seed: int, env_config: dict, episodes: int, agent_config: DQNConfig, checkpoint: str | None):
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    agent = DQNAgent(obs["flat"].shape[0], env.action_dim(), agent_config)
    history = []
    for episode in range(episodes):
        obs = env.reset()
        done = False
        losses = []
        while not done:
            action = agent.select_action(obs["flat"], obs["action_mask"], explore=True)
            next_obs, reward, done, info = env.step(action)
            agent.remember(
                obs["flat"], action, reward, next_obs["flat"], float(done),
                next_obs["action_mask"],
            )
            loss = agent.train_step()
            if loss is not None:
                losses.append(loss)
            obs = next_obs
        metrics = env.metrics()
        metrics.update({
            "episode": episode,
            "seed": seed,
            "epsilon": float(agent.epsilon),
            "mean_loss": float(np.mean(losses)) if losses else 0.0,
            "train_steps": len(losses),
        })
        history.append(metrics)
    if checkpoint:
        torch.save({
            "agent_config": agent_config.__dict__,
            "env_config": env_config,
            "state_dict": agent.online.state_dict(),
        }, checkpoint)
    return history


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--ticks", type=int, default=120)
    parser.add_argument("--vehicles", type=int, default=100)
    parser.add_argument("--controllers", type=int, default=3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--mu", type=float, default=0.0)
    parser.add_argument("--hotspot", type=float, default=1.0)
    parser.add_argument("--json", required=True)
    parser.add_argument("--checkpoint")
    args = parser.parse_args()
    env_config = {
        "ticks": args.ticks,
        "vehicles": args.vehicles,
        "K": args.controllers,
        "R": 15,
        "hotspot_mult": args.hotspot,
    }
    if args.mu:
        env_config["mu_override"] = args.mu
    history = train_one(
        args.seed,
        env_config,
        args.episodes,
        DQNConfig(),
        args.checkpoint,
    )
    pathlib.Path(args.json).write_text(json.dumps({
        "name": "B4_dqn_smoke",
        "config": env_config,
        "history": history,
    }, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.json} ({len(history)} episodes)")


if __name__ == "__main__":
    main()
