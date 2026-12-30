#!/usr/bin/env python3
"""Paired bootstrap differences B4 - B1/B2 on matched eval seeds."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np


def main():
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    d = json.loads(src.read_text())
    rows = d["rows"]
    res = {}
    for bms in [0.0, 1000.0]:
        cell_rows = [r for r in rows if r["utilization"] == 0.95 and r["blackout_ms"] == bms]
        b4 = {}
        for r in cell_rows:
            if r["policy"] == "B4_dqn":
                b4[(r["train_seed"], r["eval_seed"])] = float(r["jain_mean"])
        for base in ["B1_greedy_budget2", "B2_threshold"]:
            base_map = {r["eval_seed"]: float(r["jain_mean"]) for r in cell_rows
                        if r["policy"] == base}
            diffs = []
            for t in sorted({k[0] for k in b4}):
                evals = sorted(base_map)
                diffs.append(float(np.mean([b4[(t, e)] - base_map[e] for e in evals])))
            diffs = np.asarray(diffs)
            rng = np.random.default_rng(0)
            draws = rng.choice(diffs, size=(10000, len(diffs)), replace=True).mean(axis=1)
            res[f"{bms:g}|{base}"] = {
                "n_train_seeds": int(len(diffs)),
                "n_eval_seeds": int(len(base_map)),
                "b4_minus_baseline_mean": float(diffs.mean()),
                "ci_low": float(np.percentile(draws, 2.5)),
                "ci_high": float(np.percentile(draws, 97.5)),
                "prob_b4_worse": float(np.mean(draws < 0)),
                "per_seed_diffs": [float(x) for x in diffs],
            }
            print(f"blackout={bms:g} B4-{base}: mean={diffs.mean():.4f} "
                  f"CI=({np.percentile(draws,2.5):.4f},{np.percentile(draws,97.5):.4f}) "
                  f"P(worse)={np.mean(draws<0):.3f}")
    out.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
