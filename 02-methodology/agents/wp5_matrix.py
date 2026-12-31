#!/usr/bin/env python3
"""Bounded WP5.1/5.2 matrix: density x K x mobility x agents."""
from __future__ import annotations
import argparse
import json
import pathlib
import sys
import numpy as np
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from dqn import DQNConfig
from experiment_runner import run_once
from lstm_dqn import LSTMDQNConfig
from train_dqn import evaluate_dqn, train_one as train_dqn_one
from train_lstm_dqn import evaluate_lstm_dqn, train_one as train_lstm_one

ap = argparse.ArgumentParser()
ap.add_argument("--output", required=True)
ap.add_argument("--vehicles", default="150,250,350")
ap.add_argument("--controllers", default="3,5")
ap.add_argument("--mobility", default="0,1")
ap.add_argument("--episodes", type=int, default=10)
ap.add_argument("--train-seed", type=int, default=0)
ap.add_argument("--eval-seeds", default="100,101,102")
args = ap.parse_args()
vs = [int(x) for x in args.vehicles.split(",")]
ks = [int(x) for x in args.controllers.split(",")]
mobs = [int(x) for x in args.mobility.split(",")]
evals = [int(x) for x in args.eval_seeds.split(",")]
rows = []
for v in vs:
    for k in ks:
        for mob in mobs:
            cfg = {"ticks": 200, "vehicles": v, "K": k, "R": 15, "mu_override": 45.0,
                   "hotspot_mult": 5.0, "moving_hotspot": bool(mob)}
            scen = f"v{v}-k{k}-mob{mob}"
            for p in ("B0_static", "B1_greedy", "B2_threshold", "B6_marwein"):
                for seed in evals:
                    r = run_once(p, cfg, seed)
                    rows.append({**r, "scenario": scen, "policy": p,
                                 "train_seed": None, "eval_seed": seed})
            _, ag = train_dqn_one(args.train_seed, cfg, args.episodes,
                                  DQNConfig(seed=args.train_seed), None)
            for r in evaluate_dqn(ag, cfg, evals):
                rows.append({"scenario": scen, "policy": "B4_dqn",
                             "train_seed": args.train_seed, "eval_seed": r.pop("seed"), **r})
            _, ag = train_lstm_one(args.train_seed, cfg, args.episodes,
                                   LSTMDQNConfig(seed=args.train_seed), None)
            for r in evaluate_lstm_dqn(ag, cfg, evals):
                rows.append({"scenario": scen, "policy": "B5_lstm_dqn",
                             "train_seed": args.train_seed, "eval_seed": r.pop("seed"), **r})
            print("done", scen, flush=True)
summary = {}
keys = ["jain_mean", "served_fraction", "queue_jain_mean", "migrations",
        "packet_loss_rate", "overload_tick_fraction"]
grouped = defaultdict(list)
for r in rows:
    grouped[(r["scenario"], r["policy"])].append(r)
for (scen, p), rs in grouped.items():
    summary.setdefault(scen, {})[p] = {
        k: {"mean": float(np.mean([r[k] for r in rs])),
            "std": float(np.std([r[k] for r in rs], ddof=1)) if len(rs) > 1 else 0.0}
        for k in keys}
pathlib.Path(args.output).write_text(json.dumps(
    {"args": vars(args), "summary": summary, "rows": rows}, indent=2, sort_keys=True) + "\n")
for scen in summary:
    print(scen, {p: round(summary[scen][p]["jain_mean"]["mean"], 3)
                 for p in summary[scen]})
