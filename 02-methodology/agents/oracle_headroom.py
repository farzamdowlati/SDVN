#!/usr/bin/env python3
"""Offline oracle headroom for switch-to-controller assignment (K=3, R=15)."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
from baselines import GreedyBudgetPolicy
from sdvn_env import Config, SDVNEnv


def jain(x):
    x = np.asarray(x, dtype=float)
    s = x.sum()
    if s <= 0:
        return 1.0
    return float(s * s / (len(x) * np.sum(x * x)))


def optimal_partition(weights: np.ndarray, k: int = 3):
    """Exact minimum-max-load K-way partition by branch-and-bound; returns assignment."""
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
            if round(bins[b], 12) in seen:
                continue
            seen.add(round(bins[b], 12))
            bins[b] += w[i]
            assign[i] = b
            rec(i + 1)
            bins[b] -= w[i]

    rec(0)
    original = np.zeros(len(w), dtype=int)
    original[order] = best_assign[0]
    return original, best[0]


def eval_cell(util: float, blackout: float, eval_seeds, ticks=200, vehicles=250):
    cfg = {"ticks": ticks, "vehicles": vehicles, "K": 3, "R": 15, "hotspot_mult": 5.0,
           "mu_override": 0.0, "target_util": util, "migration_blackout_ms": blackout,
           "blackout_service_mult": 0.5}
    rows = []
    for seed in eval_seeds:
        env = SDVNEnv(Config(**cfg, seed=seed))
        obs = env.reset()
        policy = GreedyBudgetPolicy(2)
        cur_jain, opt_jain, cur_max, opt_max = [], [], [], []
        done = False
        while not done:
            action = policy(env, obs)
            obs, _, done, _ = env.step(action)
            load_rsu = env.zone_veh * env.cfg.per_vehicle_rate * env.rsu_weight
            cur = np.bincount(env.last_ctrl, weights=load_rsu, minlength=env.cfg.K)
            assign, _ = optimal_partition(load_rsu, env.cfg.K)
            opt = np.bincount(assign, weights=load_rsu, minlength=env.cfg.K)
            cur_jain.append(jain(cur)); opt_jain.append(jain(opt))
            cur_max.append(float(cur.max())); opt_max.append(float(opt.max()))
        rows.append({
            "seed": seed,
            "current_load_jain_mean": float(np.mean(cur_jain)),
            "oracle_load_jain_mean": float(np.mean(opt_jain)),
            "jain_headroom_mean": float(np.mean(np.array(opt_jain) - np.array(cur_jain))),
            "current_max_load_mean": float(np.mean(cur_max)),
            "oracle_max_load_mean": float(np.mean(opt_max)),
            "max_load_headroom_mean": float(np.mean(np.array(cur_max) - np.array(opt_max))),
        })
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--utilizations", default="0.74,0.95")
    parser.add_argument("--blackouts", default="0,100")
    parser.add_argument("--eval-seeds", default="100,101,102,103,104")
    parser.add_argument("--ticks", type=int, default=200)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    seeds = [int(x) for x in args.eval_seeds.split(",")]
    out = {"utilizations": [float(x) for x in args.utilizations.split(",")],
           "blackouts": [float(x) for x in args.blackouts.split(",")],
           "eval_seeds": seeds, "ticks": args.ticks, "cells": {}}
    for util in out["utilizations"]:
        for bms in out["blackouts"]:
            rows = eval_cell(util, bms, seeds, args.ticks)
            out["cells"][f"{util}|{bms:g}"] = rows
            print(f"util={util} blackout={bms:g} "
                  f"curJain={np.mean([r['current_load_jain_mean'] for r in rows]):.3f} "
                  f"oracleJain={np.mean([r['oracle_load_jain_mean'] for r in rows]):.3f} "
                  f"headroom={np.mean([r['jain_headroom_mean'] for r in rows]):.4f}")
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
