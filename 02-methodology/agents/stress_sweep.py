#!/usr/bin/env python3
"""Stress sweep: utilization x migration-blackout duration."""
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
from baselines import BASELINES, GreedyBudgetPolicy
from dqn import DQNConfig
from sdvn_env import Config, SDVNEnv
from train_dqn import evaluate_dqn, train_one

KEYS = ["jain_mean", "queue_jain_mean", "max_controller_load_ratio_mean",
        "max_controller_load_ratio_p95", "max_queue_over_mu_mean",
        "realized_utilization", "overload_ticks", "overload_tick_fraction",
        "migrations", "migration_cost", "remigrations", "blackout_exposure_ms",
        "packet_loss_rate", "handover_fano"]


def run_policy(policy_factory, env_config: dict, seed: int) -> dict:
    env = SDVNEnv(Config(**env_config, seed=seed))
    obs = env.reset()
    policy = policy_factory()
    done = False
    while not done:
        action = policy(env, obs)
        obs, _, done, _ = env.step(action)
    return {**env.metrics(), "mu": float(env.cfg.mu), "capacity": float(env.cfg.capacity)}


def bootstrap_ci(vals, seed=0, samples=2000):
    vals = np.asarray(vals, dtype=float)
    if len(vals) == 1:
        return float(vals[0]), float(vals[0])
    rng = np.random.default_rng(seed)
    draws = rng.choice(vals, size=(samples, len(vals)), replace=True).mean(axis=1)
    return float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def aggregate(rows: list[dict]) -> dict:
    units = defaultdict(list)
    for r in rows:
        key = (r["policy"], r["train_seed"] if r.get("train_seed") is not None else ("eval", r["eval_seed"]))
        units[key].append(r)
    groups = list(units.values())
    out = {"n_units": len(groups), "n_runs": len(rows)}
    for k in KEYS:
        unit_means = np.array([np.mean([float(x[k]) for x in g]) for g in groups])
        lo, hi = bootstrap_ci(unit_means)
        out[k] = {"mean": float(unit_means.mean()), "ci_low": lo, "ci_high": hi,
                  "std": float(unit_means.std(ddof=1)) if len(unit_means) > 1 else 0.0}
    out["mu"] = float(rows[0]["mu"])
    out["capacity"] = float(rows[0]["capacity"])
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--utilizations", default="0.74,0.85,0.95")
    parser.add_argument("--blackouts", default="0,10,32,100")
    parser.add_argument("--train-seeds", default="0,1,2,3,4")
    parser.add_argument("--eval-seeds", default="100,101,102,103,104")
    parser.add_argument("--episodes", type=int, default=50)
    parser.add_argument("--ticks", type=int, default=200)
    parser.add_argument("--vehicles", type=int, default=250)
    parser.add_argument("--hotspot", type=float, default=5.0)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    utils = [float(x) for x in args.utilizations.split(",") if x.strip()]
    blackouts = [float(x) for x in args.blackouts.split(",") if x.strip()]
    train_seeds = [int(x) for x in args.train_seeds.split(",") if x.strip()]
    eval_seeds = [int(x) for x in args.eval_seeds.split(",") if x.strip()]
    base = {"ticks": args.ticks, "vehicles": args.vehicles, "K": 3, "R": 15,
            "hotspot_mult": args.hotspot, "mu_override": 0.0, "target_util": 0.74,
            "blackout_service_mult": 0.5}
    rows = []
    for util in utils:
        for bms in blackouts:
            cfg = {**base, "target_util": util, "migration_blackout_ms": bms}
            # B1 budget-2 and B2 threshold
            for pname, factory in [
                ("B0_static", lambda: BASELINES["B0_static"]),
                ("B1_greedy_budget2", lambda: GreedyBudgetPolicy(2)),
                ("B2_threshold", lambda: BASELINES["B2_threshold"]),
            ]:
                for seed in eval_seeds:
                    r = run_policy(factory, cfg, seed)
                    rows.append({"policy": pname, "train_seed": None, "eval_seed": seed,
                                 "utilization": util, "blackout_ms": bms, **r})
            # B4 DQN: explicit 50-episode tuning budget per cell, 5 training seeds
            probe = SDVNEnv(Config(**cfg, seed=eval_seeds[0]))
            probe.reset()
            for seed in train_seeds:
                history, agent = train_one(seed, cfg, args.episodes, DQNConfig(seed=seed), None)
                for r in evaluate_dqn(agent, cfg, eval_seeds):
                    rows.append({"policy": "B4_dqn", "train_seed": seed,
                                 "eval_seed": r.pop("seed"), "utilization": util,
                                 "blackout_ms": bms, "mu": float(probe.cfg.mu),
                                 "capacity": float(probe.cfg.capacity), **r})
            cells = [r for r in rows if r["utilization"] == util and r["blackout_ms"] == bms]
            for pname in ["B0_static", "B1_greedy_budget2", "B2_threshold", "B4_dqn"]:
                s = aggregate([r for r in cells if r["policy"] == pname])
                print(f"util={util} blackout={bms:g}ms {pname} "
                      f"realutil={s['realized_utilization']['mean']:.3f} "
                      f"maxratio={s['max_controller_load_ratio_mean']['mean']:.3f} "
                      f"ovfrac={s['overload_tick_fraction']['mean']:.3f} "
                      f"mig={s['migrations']['mean']:.1f} "
                      f"jain={s['jain_mean']['mean']:.3f} "
                      f"ci=({s['jain_mean']['ci_low']:.3f},{s['jain_mean']['ci_high']:.3f})")
    grouped = defaultdict(list)
    for r in rows:
        grouped[(r["utilization"], r["blackout_ms"], r["policy"])].append(r)
    summary = {f"{u}|{b:g}|{p}": aggregate(rs) for (u, b, p), rs in sorted(grouped.items())}
    out = {"base_config": base, "episodes": args.episodes, "train_seeds": train_seeds,
           "eval_seeds": eval_seeds, "utilizations": utils, "blackouts": blackouts,
           "rows": rows, "summary": summary}
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
