#!/usr/bin/env python3
"""Rebuilt oracle headroom check on the corrected environment.

Objective: minimum-maximum instantaneous offered load (max load / mu).
Reports max-load headroom and load-Jain headroom; the oracle is an optimistic
static re-partition every tick, ignoring migration/cooldown dynamics.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from baselines import BASELINES, GreedyBudgetPolicy
from sdvn_env import Config, SDVNEnv


def jain(x):
    x = np.asarray(x, dtype=float)
    s = x.sum()
    if s <= 0:
        return 1.0
    return float(s * s / (len(x) * np.sum(x * x)))


def optimal_partition(weights: np.ndarray, k: int = 3):
    w = np.sort(np.asarray(weights, dtype=float))[::-1]
    order = np.argsort(weights)[::-1]
    bins = np.zeros(k)
    assign = np.zeros(len(w), dtype=int)
    best = [float("inf")]
    best_assign = [None]

    def rec(i):
        if i == len(w):
            m = float(bins.max())
            if m < best[0]:
                best[0] = m
                best_assign[0] = assign.copy()
            return
        if float(bins.max()) >= best[0]:
            return
        seen = set()
        for b in range(k):
            key = round(bins[b], 12)
            if key in seen:
                continue
            seen.add(key)
            bins[b] += w[i]
            assign[i] = b
            rec(i + 1)
            bins[b] -= w[i]

    rec(0)
    original = np.zeros(len(w), dtype=int)
    original[order] = best_assign[0]
    return original, best[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--utilizations", default="0.74,0.95")
    parser.add_argument("--blackouts", default="0")
    parser.add_argument("--eval-seeds", default="100")
    parser.add_argument("--ticks", type=int, default=100)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    seeds = [int(x) for x in args.eval_seeds.split(",")]
    utils = [float(x) for x in args.utilizations.split(",")]
    blackouts = [float(x) for x in args.blackouts.split(",")]
    out = {"utilizations": utils, "blackouts": blackouts, "eval_seeds": seeds,
           "ticks": args.ticks, "cells": {}}
    for util in utils:
        for bms in blackouts:
            cfg = {"ticks": args.ticks, "vehicles": 250, "K": 3, "R": 15,
                   "hotspot_mult": 5.0, "target_util": util, "mu_override": 0.0,
                   "migration_blackout_ms": bms, "blackout_service_mult": 0.5}
            cell = {}
            for pname, factory in [
                ("B0_static", lambda: BASELINES["B0_static"]),
                ("B1_greedy_budget2", lambda: GreedyBudgetPolicy(2)),
            ]:
                rows = []
                for seed in seeds:
                    env = SDVNEnv(Config(**cfg, seed=seed))
                    obs = env.reset()
                    policy = factory()
                    cur_ratio, opt_ratio, cur_jain = [], [], []
                    done = False
                    while not done:
                        obs, _, done, _ = env.step(policy(env, obs))
                        load_rsu = env.zone_veh * env.cfg.per_vehicle_rate * env.rsu_weight
                        cur = np.bincount(env.last_ctrl, weights=load_rsu, minlength=env.cfg.K)
                        assign, _ = optimal_partition(load_rsu, env.cfg.K)
                        opt = np.bincount(assign, weights=load_rsu, minlength=env.cfg.K)
                        cur_ratio.append(float(cur.max() / max(env.cfg.mu, 1e-9)))
                        opt_ratio.append(float(opt.max() / max(env.cfg.mu, 1e-9)))
                        cur_jain.append(jain(cur))
                    m = env.metrics()
                    rows.append({
                        "seed": seed,
                        "current_max_ratio": float(np.mean(cur_ratio)),
                        "oracle_max_ratio": float(np.mean(opt_ratio)),
                        "max_ratio_headroom": float(np.mean(np.array(cur_ratio) - np.array(opt_ratio))),
                        "current_load_jain": float(np.mean(cur_jain)),
                        "env_load_jain_excl_migration": m["jain_load_excl_migration_mean"],
                        "env_queue_jain": m["queue_jain_mean"],
                    })
                cell[pname] = rows
                print(pname, "util", util, "ba", bms,
                      "curmax", np.mean([r["current_max_ratio"] for r in rows]),
                      "ormax", np.mean([r["oracle_max_ratio"] for r in rows]),
                      "headroom", np.mean([r["max_ratio_headroom"] for r in rows]))
            out["cells"][f"{util}|{bms:g}"] = cell
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
