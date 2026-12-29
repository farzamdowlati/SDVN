#!/usr/bin/env python3
"""Compare the LSTM forecaster against a persistence baseline."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from baselines import BASELINES
from lstm_dqn import LSTMDQNAgent, LSTMDQNConfig
from sdvn_env import Config, SDVNEnv
from train_lstm_dqn import train_one


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--ticks", type=int, default=200)
    args = parser.parse_args()
    env_config = {"ticks": args.ticks, "vehicles": 150, "K": 3, "R": 15,
                  "mu_override": 45.0, "hotspot_mult": 5.0}
    history, agent = train_one(0, env_config, args.episodes, LSTMDQNConfig(), None)
    env = SDVNEnv(Config(**env_config, seed=0))
    obs = env.reset()
    forecast_errors, persistence_errors = [], []
    q_spreads = []
    while True:
        action = BASELINES["B1_greedy"](env, obs)
        next_obs, _, done, _ = env.step(action)
        predicted = agent.forecast(obs["window"]).numpy()
        target = agent._forecast_target(next_obs["window"])
        persistence = np.asarray(obs["window"], dtype=np.float32)[-1, :, 0:2].sum(axis=1)
        persistence = persistence / max(float(agent.config.forecast_scale), 1e-9)
        forecast_errors.append(float(np.mean((predicted - target) ** 2)))
        persistence_errors.append(float(np.mean((persistence - target) ** 2)))
        q = agent.dqn.q_values(agent.state(obs)).numpy()
        q_spreads.append(float(q.max() - q.min()))
        obs = next_obs
        if done:
            break
    result = {
        "config": env_config,
        "training_history": history,
        "forecast_mse_mean": float(np.mean(forecast_errors)),
        "persistence_mse_mean": float(np.mean(persistence_errors)),
        "forecast_beats_persistence": bool(np.mean(forecast_errors) < np.mean(persistence_errors)),
        "q_spread_mean": float(np.mean(q_spreads)),
        "q_spread_p95": float(np.percentile(q_spreads, 95)),
    }
    pathlib.Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in result if k != "training_history"}, indent=2))


if __name__ == "__main__":
    main()
