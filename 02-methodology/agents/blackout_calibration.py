#!/usr/bin/env python3
"""Calibrate Tier-1 blackout to Tier-2 measured gaps and sweep ±2x."""
from __future__ import annotations
import json
import pathlib
import sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
sys.path.insert(0, str(ROOT / "mn_wifi"))
from baselines import b1_greedy
from trace_env import TraceSDVNEnv
from b4_policy import B4Policy

LOAD = ROOT / "realmap/data/lust_28800_175s_loads.json"
POLICY = ROOT / "mn_wifi/trace_b4_seed0_policy.json"
OUT = ROOT / "realmap/data/blackout_calibration.json"
# Tier-2: controller re-point 15.7-24.5 ms; station handover ~229 ms
BMS = [0.0, 8.0, 16.0, 25.0, 32.0, 115.0, 229.0, 458.0, 1000.0]
SEEDS = [100, 101, 102, 103, 104]


def run(policy, seed, bms):
    env = TraceSDVNEnv(LOAD, target_util=0.95, seed=seed)
    env.cfg.migration_blackout_ms = bms
    obs = env.reset(); done = False
    while not done:
        a = b4.act(obs) if policy == "B4" else b1_greedy(env, obs)
        obs, _, done, _ = env.step(a)
    m = env.metrics()
    return {k: float(m[k]) for k in ("jain_mean", "served_fraction", "packet_loss_rate",
                                     "overload_tick_fraction", "migrations",
                                     "blackout_exposure_ms", "queue_jain_mean")}


if __name__ == "__main__":
    b4 = B4Policy(str(POLICY))
    out = {"bms_values": BMS, "seeds": SEEDS, "cells": {}}
    for bms in BMS:
        cell = {}
        for p in ("B1", "B4"):
            rows = [run(p, s, bms) for s in SEEDS]
            cell[p] = {k: {"mean": float(np.mean([r[k] for r in rows])),
                           "std": float(np.std([r[k] for r in rows], ddof=1))}
                       for k in rows[0]}
        out["cells"][f"{bms:g}"] = cell
        print(f"bms={bms:g} B1 jain={cell['B1']['jain_mean']['mean']:.4f} "
              f"served={cell['B1']['served_fraction']['mean']:.3f} | "
              f"B4 jain={cell['B4']['jain_mean']['mean']:.4f} "
              f"served={cell['B4']['served_fraction']['mean']:.3f}")
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
