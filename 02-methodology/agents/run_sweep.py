#!/usr/bin/env python3
"""Multi-seed B4/B5 vs classical baseline sweep on one fixed scenario."""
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
from dqn import DQNConfig
from experiment_runner import run_once
from lstm_dqn import LSTMDQNConfig
from recurrent_dqn import RecurrentDQNConfig
from train_dqn import evaluate_dqn, train_one as train_dqn_one
from train_lstm_dqn import evaluate_lstm_dqn, train_one as train_lstm_one
from train_recurrent_dqn import evaluate_recurrent, train_one as train_recurrent_one


def aggregate(rows: list[dict]) -> dict:
    keys = ["jain_mean", "p95_latency", "packet_loss_rate", "overload_events",
            "overload_ticks", "blackout_ticks", "migrations", "migration_cost", "remigrations",
            "handover_induced_migrations", "handover_induced_migration_rate",
            "lead_time_mean", "lead_time_events", "handover_storm_ticks",
            "handover_storm_imbalance_mean"]
    grouped = defaultdict(list)
    for row in rows:
        if row.get("train_seed") is not None:
            unit = ("train", row["train_seed"])
        else:
            unit = ("eval", row.get("eval_seed"))
        grouped[unit].append(row)
    units = list(grouped.values())
    out = {}
    for key in keys:
        unit_means = np.array([
            np.mean([float(r[key]) for r in group])
            for group in units
        ], dtype=float)
        out[key] = {
            "mean": float(unit_means.mean()),
            "std": float(unit_means.std(ddof=1)) if len(unit_means) > 1 else 0.0,
            "ci95": float(1.96 * unit_means.std(ddof=1) / np.sqrt(len(unit_means)))
                    if len(unit_means) > 1 else 0.0,
        }
    out["n_runs"] = len(rows)
    out["n_units"] = len(units)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-seeds", required=True, help="comma-separated")
    parser.add_argument("--eval-seeds", default="100,101,102")
    parser.add_argument("--episodes", type=int, default=10)
    parser.add_argument("--ticks", type=int, default=200)
    parser.add_argument("--vehicles", type=int, default=100)
    parser.add_argument("--controllers", type=int, default=3)
    parser.add_argument("--mu", type=float, default=45.0)
    parser.add_argument("--hotspot", type=float, default=5.0)
    parser.add_argument("--migration-blackout", type=int, default=0)
    parser.add_argument("--blackout-service-mult", type=float, default=0.5)
    parser.add_argument("--include-recurrent", action="store_true")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    train_seeds = [int(x) for x in args.train_seeds.split(",") if x.strip()]
    eval_seeds = [int(x) for x in args.eval_seeds.split(",") if x.strip()]
    env_config = {
        "ticks": args.ticks,
        "vehicles": args.vehicles,
        "K": args.controllers,
        "R": 15,
        "mu_override": args.mu,
        "hotspot_mult": args.hotspot,
    }
    if args.migration_blackout:
        env_config["migration_blackout"] = args.migration_blackout
        env_config["blackout_service_mult"] = args.blackout_service_mult
    rows: list[dict] = []
    for policy in ["B0_static", "B1_greedy", "B2_threshold", "B3_random"]:
        for seed in eval_seeds:
            r = run_once(policy, env_config, seed)
            rows.append({"policy": policy, "train_seed": None, "eval_seed": seed, **r})
    for seed in train_seeds:
        history, agent = train_dqn_one(seed, env_config, args.episodes, DQNConfig(seed=seed), None)
        for r in evaluate_dqn(agent, env_config, eval_seeds):
            rows.append({"policy": "B4_dqn", "train_seed": seed, "eval_seed": r.pop("seed"), **r})
        history, agent = train_lstm_one(seed, env_config, args.episodes, LSTMDQNConfig(seed=seed), None)
        for r in evaluate_lstm_dqn(agent, env_config, eval_seeds):
            rows.append({"policy": "B5_lstm_dqn", "train_seed": seed, "eval_seed": r.pop("seed"), **r})
        if args.include_recurrent:
            history, agent = train_recurrent_one(
                seed, env_config, args.episodes, RecurrentDQNConfig(seed=seed), None
            )
            for r in evaluate_recurrent(agent, env_config, eval_seeds):
                rows.append({"policy": "R1_recurrent_dqn", "train_seed": seed,
                             "eval_seed": r.pop("seed"), **r})
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["policy"]].append(row)
    summary = {policy: aggregate(rows) for policy, rows in grouped.items()}
    pathlib.Path(args.output).write_text(json.dumps({
        "config": env_config,
        "train_seeds": train_seeds,
        "eval_seeds": eval_seeds,
        "episodes": args.episodes,
        "rows": rows,
        "summary": summary,
    }, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.output} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
