#!/usr/bin/env python3
"""Convert a SUMO vehicle trace CSV into per-tick RSU counts and controller handovers."""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
from collections import defaultdict

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", required=True)
    ap.add_argument("--rsus", required=True)
    ap.add_argument("--controllers", type=int, default=3)
    ap.add_argument("--step-length", type=float, default=1.0)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    rsus = []
    with open(args.rsus, newline="") as f:
        for r in csv.DictReader(f):
            rsus.append((r["id"], float(r["x"]), float(r["y"])))
    rsus.sort(key=lambda z: (z[1], z[2]))
    rsu_ids = [r[0] for r in rsus]
    idx = {rid: i for i, rid in enumerate(rsu_ids)}
    R = len(rsu_ids)
    K = int(args.controllers)
    if R % K:
        raise ValueError(f"R={R} must be divisible by K={K}")
    rsu_ctrl = np.repeat(np.arange(K), R // K).astype(int).tolist()
    raw_rows = []
    with open(args.trace, newline="") as f:
        for r in csv.DictReader(f):
            rid = r.get("rsu_id", "")
            if not rid or rid not in idx:
                raise ValueError(f"invalid/empty rsu_id in trace: {rid!r}")
            raw_rows.append((float(r["tick"]), r["vehicle"], rid))
    if not raw_rows:
        raise ValueError("empty trace")
    tmin = min(t for t, _, _ in raw_rows)
    tmax = max(t for t, _, _ in raw_rows)
    ticks = list(np.arange(tmin, tmax + args.step_length, args.step_length))
    tick_set = set(raw_rows)
    rows = {t: {} for t in ticks}
    for t, vid, rid in raw_rows:
        rows[t][vid] = rid
    tmap = {float(t): i for i, t in enumerate(ticks)}
    counts = np.zeros((len(ticks), R), dtype=int)
    handover_by_rsu = np.zeros((len(ticks), R), dtype=int)
    handover = np.zeros((len(ticks), K), dtype=int)
    prev = {}
    for t in ticks:
        ti = tmap[float(t)]
        for vid, rid in rows[t].items():
            j = idx[rid]
            counts[ti, j] += 1
            if vid in prev and prev[vid] != rid:
                handover_by_rsu[ti, j] += 1
            prev[vid] = rid
        handover[ti] = np.bincount(
            rsu_ctrl, weights=handover_by_rsu[ti], minlength=K
        ).astype(int)
    out = {
        "rsu_ids": rsu_ids,
        "rsu_x": [r[1] for r in rsus],
        "rsu_y": [r[2] for r in rsus],
        "rsu_ctrl": rsu_ctrl,
        "ticks": ticks,
        "counts": counts.tolist(),
        "handover_by_rsu": handover_by_rsu.tolist(),
        "handover_in": handover.tolist(),
        "source": str(pathlib.Path(args.trace).name),
        "n_ticks": len(ticks),
        "n_rsus": R,
        "n_controllers": K,
    }
    pathlib.Path(args.output).write_text(json.dumps(out) + "\n")
    print(f"wrote {args.output}: {len(ticks)} ticks, {R} RSUs, mean vehicles/tick {counts.sum(1).mean():.1f}, handovers {int(handover.sum())}")


if __name__ == "__main__":
    main()
