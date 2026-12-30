#!/usr/bin/env python3
"""Evaluate B6 Marwein-style baseline on the stress grid."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from baselines import BASELINES
from sdvn_env import Config, SDVNEnv


def main():
    out = {"cells": {}}
    for util in [0.74, 0.85, 0.95]:
        for bms in [0.0, 10.0, 32.0, 100.0, 1000.0]:
            rows = []
            for seed in [100, 101, 102, 103, 104]:
                cfg = {"ticks": 200, "vehicles": 250, "K": 3, "R": 15,
                       "hotspot_mult": 5.0, "target_util": util, "mu_override": 0.0,
                       "migration_blackout_ms": bms, "blackout_service_mult": 0.5}
                env = SDVNEnv(Config(**cfg, seed=seed))
                obs = env.reset()
                policy = BASELINES["B6_marwein"]
                done = False
                while not done:
                    action = policy(env, obs)
                    if action:
                        pass
                    obs, _, done, _ = env.step(action)
                m = env.metrics()
                rows.append({"seed": seed, **m})
            s = {k: float(np.mean([r[k] for r in rows])) for k in
                 ["jain_mean", "queue_jain_mean", "realized_utilization",
                  "max_controller_load_ratio_mean", "overload_tick_fraction",
                  "migrations", "migration_cost", "packet_loss_rate"]}
            out["cells"][f"{util}|{bms:g}"] = {"summary": s, "rows": rows}
            print(f"util={util} blackout={bms:g} B6 jain={s['jain_mean']:.3f} "
                  f"mig={s['migrations']:.1f} ov={s['overload_tick_fraction']:.3f}")
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
