#!/usr/bin/env python3
"""Evaluate B0/B1/B2/B6 on a trace-backed LuST env and emit per-seed metrics."""
from __future__ import annotations
import argparse
import json
import pathlib
import sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from baselines import BASELINES
from trace_env import TraceSDVNEnv

ap = argparse.ArgumentParser()
ap.add_argument("--loads", required=True)
ap.add_argument("--output", required=True)
ap.add_argument("--seeds", default="100,101,102,103,104")
ap.add_argument("--target-util", type=float, default=0.95)
ap.add_argument("--policies", default="B0_static,B1_greedy,B2_threshold,B6_marwein")
args = ap.parse_args()
seeds = [int(x) for x in args.seeds.split(",")]
policies = [x.strip() for x in args.policies.split(",") if x.strip()]
rows = []
for pname in policies:
    for seed in seeds:
        env = TraceSDVNEnv(args.loads, target_util=args.target_util, seed=seed)
        obs = env.reset()
        done = False
        while not done:
            obs, _, done, _ = env.step(BASELINES[pname](env, obs))
        rows.append({"policy": pname, "seed": seed, **env.metrics()})
keys = ["jain_mean", "queue_jain_mean", "served_fraction", "packet_loss_rate",
        "migrations", "migration_cost", "overload_tick_fraction",
        "max_controller_load_ratio_mean", "p95_latency", "offered_requests",
        "served_requests", "accounting_residual"]
summary = {}
for p in policies:
    pr = [r for r in rows if r["policy"] == p]
    summary[p] = {k: {"mean": float(np.mean([r[k] for r in pr])),
                      "std": float(np.std([r[k] for r in pr], ddof=1)) if len(pr) > 1 else 0.0}
                  for k in keys}
pathlib.Path(args.output).write_text(json.dumps(
    {"loads": args.loads, "seeds": seeds, "target_util": args.target_util,
     "rows": rows, "summary": summary}, indent=2, sort_keys=True) + "\n")
for p in policies:
    s = summary[p]
    print(p, {k: round(s[k]["mean"], 4) for k in
              ("jain_mean", "queue_jain_mean", "served_fraction", "migrations",
               "overload_tick_fraction")})
