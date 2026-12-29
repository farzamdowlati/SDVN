#!/usr/bin/env python3
"""Train/evaluate the approved LSTM-forecast -> DQN architecture (B5)."""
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
from lstm_dqn import LSTMDQNAgent, LSTMDQNConfig
from sdvn_env import Config, SDVNEnv


def train_one(seed: int, env_config: dict, episodes: int, config: LSTMDQNConfig, checkpoint: str | None):
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    config.forecast_scale = max(float(env.cfg.mu), 1.0)
    agent = LSTMDQNAgent(obs, env.action_dim(), config)
    history = []
    for episode in range(episodes):
        obs = env.reset()
        state = agent.state(obs)
        done = False
        dqn_losses, forecast_losses = [], []
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            next_state = agent.state(next_obs)
            forecast_losses.append(
                agent.update_forecaster(obs["window"], next_obs["window"])
            )
            agent.remember(state, action, reward, next_state, float(done), next_obs["action_mask"])
            loss = agent.train_step()
            if loss is not None:
                dqn_losses.append(loss)
            obs, state = next_obs, next_state
        metrics = env.metrics()
        metrics.update({
            "episode": episode,
            "seed": seed,
            "epsilon": float(agent.dqn.epsilon),
            "mean_dqn_loss": float(np.mean(dqn_losses)) if dqn_losses else 0.0,
            "mean_forecast_loss": float(np.mean(forecast_losses)) if forecast_losses else 0.0,
            "forecast_scale": float(config.forecast_scale),
            "train_steps": len(dqn_losses),
        })
        history.append(metrics)
    if checkpoint:
        torch.save({
            "config": config.__dict__,
            "env_config": env_config,
            "forecaster": agent.forecaster.state_dict(),
            "dqn": agent.dqn.online.state_dict(),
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
    history = train_one(args.seed, env_config, args.episodes, LSTMDQNConfig(), args.checkpoint)
    pathlib.Path(args.json).write_text(json.dumps({
        "name": "B5_lstm_forecast_dqn_smoke",
        "config": env_config,
        "history": history,
    }, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.json} ({len(history)} episodes)")


if __name__ == "__main__":
    main()
