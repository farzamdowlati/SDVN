#!/usr/bin/env python3
"""Training-budget sweep with checkpoint evaluation and LSTM forecast skill."""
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
from baselines import GreedyBudgetPolicy
from dqn import DQNAgent, DQNConfig, observation_vector
from lstm_dqn import LSTMDQNAgent, LSTMDQNConfig
from recurrent_dqn import RecurrentDQNAgent, RecurrentDQNConfig, sequence_vector
from sdvn_env import Config, SDVNEnv
from train_dqn import evaluate_dqn
from train_lstm_dqn import evaluate_lstm_dqn
from train_recurrent_dqn import evaluate_recurrent


def metrics_keys():
    return ["jain_mean", "p95_latency", "packet_loss_rate", "overload_events",
            "overload_ticks", "blackout_ticks", "migrations", "migration_cost",
            "remigrations", "handover_induced_migrations",
            "handover_induced_migration_rate", "lead_time_mean", "lead_time_events",
            "handover_storm_ticks", "handover_storm_imbalance_mean"]


def aggregate(rows: list[dict]) -> dict:
    grouped = defaultdict(list)
    for row in rows:
        unit = row["train_seed"]
        grouped[unit].append(row)
    units = list(grouped.values())
    out = {}
    for key in metrics_keys():
        vals = np.array([np.mean([float(r[key]) for r in g]) for g in units], dtype=float)
        out[key] = {
            "mean": float(vals.mean()),
            "std": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0,
            "ci95": float(1.96 * vals.std(ddof=1) / np.sqrt(len(vals))) if len(vals) > 1 else 0.0,
        }
    out["n_units"] = len(units)
    out["n_runs"] = len(rows)
    return out


def forecast_skill(agent: LSTMDQNAgent, env_config: dict, eval_seeds: list[int]) -> dict:
    ferr, perr = [], []
    for seed in eval_seeds:
        env = SDVNEnv(Config(**env_config, seed=seed))
        obs = env.reset()
        policy = GreedyBudgetPolicy(2)
        while True:
            action = policy(env, obs)
            next_obs, _, done, _ = env.step(action)
            predicted = agent.forecast(obs["window"]).numpy()
            target = agent._forecast_target(next_obs["window"])
            persistence = np.asarray(obs["window"], dtype=np.float32)[-1, :, 0:2].sum(axis=1)
            persistence = persistence / max(float(agent.config.forecast_scale), 1e-9)
            ferr.append(float(np.mean((predicted - target) ** 2)))
            perr.append(float(np.mean((persistence - target) ** 2)))
            obs = next_obs
            if done:
                break
    fm, pm = float(np.mean(ferr)), float(np.mean(perr))
    return {"forecast_mse": fm, "persistence_mse": pm, "beats_persistence": bool(fm < pm),
            "relative_mse_vs_persistence": float(fm / pm) if pm else None}


def train_dqn_budget(seed: int, env_config: dict, max_episodes: int, checkpoints: set[int],
                     eval_seeds: list[int], rows: list, histories: dict) -> None:
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    state = observation_vector(obs)
    agent = DQNAgent(state.shape[0], env.action_dim(), DQNConfig(seed=seed))
    history = histories.setdefault(f"B4_dqn:{seed}", [])
    for episode in range(max_episodes):
        obs = env.reset(reseed=False); state = observation_vector(obs); done = False; losses = []
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            next_state = observation_vector(next_obs)
            agent.remember(state, action, reward, next_state, float(done), next_obs["action_mask"])
            loss = agent.train_step()
            if loss is not None:
                losses.append(loss)
            obs, state = next_obs, next_state
        m = env.metrics(); m.update({"episode": episode, "seed": seed,
                                     "epsilon": float(agent.epsilon),
                                     "mean_loss": float(np.mean(losses)) if losses else 0.0,
                                     "train_steps": len(losses)})
        history.append(m)
        if episode + 1 in checkpoints:
            for r in evaluate_dqn(agent, env_config, eval_seeds):
                rows.append({"policy": "B4_dqn", "train_seed": seed,
                             "budget": episode + 1, "eval_seed": r.pop("seed"), **r})


def train_lstm_budget(seed: int, env_config: dict, max_episodes: int, checkpoints: set[int],
                      eval_seeds: list[int], rows: list, histories: dict, forecast_rows: list) -> None:
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    config = LSTMDQNConfig(seed=seed)
    config.forecast_scale = max(float(env.cfg.mu), 1.0)
    agent = LSTMDQNAgent(obs, env.action_dim(), config)
    history = histories.setdefault(f"B5_lstm_dqn:{seed}", [])
    for episode in range(max_episodes):
        obs = env.reset(reseed=False); state = agent.state(obs); done = False; dqn_losses = []; fl = []
        while not done:
            action = agent.select_action(state, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            next_state = agent.state(next_obs)
            fl.append(agent.update_forecaster(obs["window"], next_obs["window"]))
            agent.remember(state, action, reward, next_state, float(done), next_obs["action_mask"])
            loss = agent.train_step()
            if loss is not None:
                dqn_losses.append(loss)
            obs, state = next_obs, next_state
        m = env.metrics(); m.update({"episode": episode, "seed": seed,
                                     "epsilon": float(agent.dqn.epsilon),
                                     "mean_dqn_loss": float(np.mean(dqn_losses)) if dqn_losses else 0.0,
                                     "mean_forecast_loss": float(np.mean(fl)) if fl else 0.0,
                                     "forecast_scale": float(config.forecast_scale),
                                     "train_steps": len(dqn_losses)})
        history.append(m)
        if episode + 1 in checkpoints:
            for r in evaluate_lstm_dqn(agent, env_config, eval_seeds):
                rows.append({"policy": "B5_lstm_dqn", "train_seed": seed,
                             "budget": episode + 1, "eval_seed": r.pop("seed"), **r})
            sk = forecast_skill(agent, env_config, eval_seeds)
            forecast_rows.append({"policy": "B5_lstm_dqn", "train_seed": seed,
                                  "budget": episode + 1, **sk})


def train_recurrent_budget(seed: int, env_config: dict, max_episodes: int, checkpoints: set[int],
                           eval_seeds: list[int], rows: list, histories: dict) -> None:
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    sequence = sequence_vector(obs)
    agent = RecurrentDQNAgent(sequence.shape[1], env.action_dim(), RecurrentDQNConfig(seed=seed))
    history = histories.setdefault(f"R1_recurrent_dqn:{seed}", [])
    for episode in range(max_episodes):
        obs = env.reset(reseed=False); sequence = sequence_vector(obs); done = False; losses = []
        while not done:
            action = agent.select_action(sequence, obs["action_mask"], explore=True)
            next_obs, reward, done, _ = env.step(action)
            next_sequence = sequence_vector(next_obs)
            agent.remember(sequence, action, reward, next_sequence, float(done), next_obs["action_mask"])
            loss = agent.train_step()
            if loss is not None:
                losses.append(loss)
            obs, sequence = next_obs, next_sequence
        m = env.metrics(); m.update({"episode": episode, "seed": seed,
                                     "epsilon": float(agent.epsilon),
                                     "mean_loss": float(np.mean(losses)) if losses else 0.0,
                                     "train_steps": len(losses)})
        history.append(m)
        if episode + 1 in checkpoints:
            for r in evaluate_recurrent(agent, env_config, eval_seeds):
                rows.append({"policy": "R1_recurrent_dqn", "train_seed": seed,
                             "budget": episode + 1, "eval_seed": r.pop("seed"), **r})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-seeds", default="0,1,2")
    parser.add_argument("--eval-seeds", default="100,101,102")
    parser.add_argument("--max-episodes", type=int, default=100)
    parser.add_argument("--checkpoints", default="10,50,100")
    parser.add_argument("--ticks", type=int, default=200)
    parser.add_argument("--vehicles", type=int, default=250)
    parser.add_argument("--controllers", type=int, default=3)
    parser.add_argument("--mu", type=float, default=45.0)
    parser.add_argument("--hotspot", type=float, default=5.0)
    parser.add_argument("--include-recurrent", action="store_true")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    train_seeds = [int(x) for x in args.train_seeds.split(",") if x.strip()]
    eval_seeds = [int(x) for x in args.eval_seeds.split(",") if x.strip()]
    checkpoints = {int(x) for x in args.checkpoints.split(",") if x.strip()}
    env_config = {"ticks": args.ticks, "vehicles": args.vehicles, "K": args.controllers,
                  "R": 15, "mu_override": args.mu, "hotspot_mult": args.hotspot}
    rows, forecast_rows, histories = [], [], {}
    for seed in train_seeds:
        train_dqn_budget(seed, env_config, args.max_episodes, checkpoints, eval_seeds, rows, histories)
        train_lstm_budget(seed, env_config, args.max_episodes, checkpoints, eval_seeds, rows, histories, forecast_rows)
        if args.include_recurrent:
            train_recurrent_budget(seed, env_config, args.max_episodes, checkpoints, eval_seeds, rows, histories)
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["policy"], row["budget"])].append(row)
    summary = {f"{p}:{b}": aggregate(rs) for (p, b), rs in sorted(grouped.items())}
    payload = {
        "config": env_config, "train_seeds": train_seeds, "eval_seeds": eval_seeds,
        "max_episodes": args.max_episodes, "checkpoints": sorted(checkpoints),
        "rows": rows, "forecast_rows": forecast_rows, "summary": summary, "histories": histories,
    }
    pathlib.Path(args.output).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    for key, s in sorted(summary.items()):
        p, b = key.rsplit(":", 1)
        print(f"{p} budget={b} jain={s['jain_mean']['mean']:.3f} "
              f"mig={s['migrations']['mean']:.1f} overload={s['overload_ticks']['mean']:.1f} "
              f"units={s['n_units']}")
    for fr in forecast_rows:
        if fr["budget"] == max(checkpoints):
            print("forecast", fr["policy"], fr["train_seed"], fr["budget"],
                  f"mse={fr['forecast_mse']:.5f} persist={fr['persistence_mse']:.5f} "
                  f"beats={fr['beats_persistence']}")


if __name__ == "__main__":
    main()
