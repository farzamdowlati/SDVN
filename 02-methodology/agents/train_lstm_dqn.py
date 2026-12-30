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
        obs = env.reset(reseed=False)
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
        agent.save(checkpoint)
    return history, agent


def evaluate_lstm_dqn(agent: LSTMDQNAgent, env_config: dict, eval_seeds: list[int]):
    rows = []
    for seed in eval_seeds:
        env = SDVNEnv(Config(**env_config, seed=seed))
        obs = env.reset()
        state = agent.state(obs)
        done = False
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=False)
            next_obs, _, done, _ = env.step(action)
            state = agent.state(next_obs)
            obs = next_obs
        metrics = env.metrics()
        metrics.update({"seed": seed, "greedy": True})
        rows.append(metrics)
    return rows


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
    parser.add_argument("--eval-seeds", default="")
    args = parser.parse_args()
    eval_seeds = [int(x) for x in args.eval_seeds.split(",") if x.strip()]
    env_config = {
        "ticks": args.ticks,
        "vehicles": args.vehicles,
        "K": args.controllers,
        "R": 15,
        "hotspot_mult": args.hotspot,
    }
    if args.mu:
        env_config["mu_override"] = args.mu
    history, agent = train_one(args.seed, env_config, args.episodes, LSTMDQNConfig(seed=args.seed), args.checkpoint)
    evaluation = evaluate_lstm_dqn(agent, env_config, eval_seeds) if eval_seeds else []
    payload = {
        "name": "B5_lstm_forecast_dqn",
        "config": env_config,
        "history": history,
        "evaluation": evaluation,
    }
    pathlib.Path(args.json).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.json} ({len(history)} episodes, {len(evaluation)} evaluation runs)")


if __name__ == "__main__":
    main()
