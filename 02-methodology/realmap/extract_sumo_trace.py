#!/usr/bin/env python3
"""Extract a 1 Hz vehicle trace from a SUMO scenario via TraCI.

Output rows: tick, vehicle_id, x, y, speed, road, rsu_id (if --rsu-file given).
This is the Tier-1.5 trace-ingestion bridge: SUMO supplies realistic mobility;
the existing tick simulator can replay/aggregate the trace.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import pathlib
import sys

if "SUMO_HOME" not in os.environ and pathlib.Path("/usr/share/sumo").exists():
    os.environ["SUMO_HOME"] = "/usr/share/sumo"
import traci  # noqa: E402


def load_rsus(path: str | None):
    if not path:
        return []
    p = pathlib.Path(path)
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text())
        return [(str(r["id"]), float(r["x"]), float(r["y"])) for r in data]
    rows = []
    with p.open(newline="") as f:
        for r in csv.DictReader(f):
            rows.append((str(r["id"]), float(r["x"]), float(r["y"])))
    return rows


def nearest_rsu(x: float, y: float, rsus) -> str:
    if not rsus:
        return ""
    return min(rsus, key=lambda r: (x - r[1]) ** 2 + (y - r[2]) ** 2)[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--net", default=None)
    ap.add_argument("--routes", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--output", required=True, help=".csv or .jsonl")
    ap.add_argument("--begin", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=300.0)
    ap.add_argument("--step-length", type=float, default=1.0)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--rsu-file", default=None)
    ap.add_argument("--sumo-bin", default="sumo")
    args = ap.parse_args()
    if not args.config and not (args.net and args.routes):
        ap.error("provide --config or both --net and --routes")
    rsus = load_rsus(args.rsu_file)
    out = pathlib.Path(args.output)
    jsonl = out.suffix.lower() == ".jsonl"
    cmd = [args.sumo_bin]
    if args.config:
        cmd += ["-c", args.config]
    else:
        cmd += ["-n", args.net, "-r", args.routes]
    cmd += ["--begin", str(args.begin), "--end", str(args.end),
            "--step-length", str(args.step_length), "--scale", str(args.scale),
            "--no-step-log", "--no-warnings"]
    traci.start(cmd)
    n = 0
    with out.open("w") as f:
        if not jsonl:
            w = csv.writer(f)
            w.writerow(["tick", "vehicle", "x", "y", "speed", "road", "rsu_id"])
        while traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            t = traci.simulation.getTime()
            for vid in traci.vehicle.getIDList():
                x, y = traci.vehicle.getPosition(vid)
                row = {"tick": t, "vehicle": vid, "x": round(x, 3),
                       "y": round(y, 3), "speed": round(traci.vehicle.getSpeed(vid), 3),
                       "road": traci.vehicle.getRoadID(vid),
                       "rsu_id": nearest_rsu(x, y, rsus)}
                if jsonl:
                    f.write(json.dumps(row) + "\n")
                else:
                    w.writerow([row[k] for k in
                                ["tick", "vehicle", "x", "y", "speed", "road", "rsu_id"]])
                n += 1
            if t >= args.end:
                break
    traci.close()
    print(f"wrote {out} ({n} rows, {len(rsus)} RSUs)")


if __name__ == "__main__":
    main()
