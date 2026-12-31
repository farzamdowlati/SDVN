#!/usr/bin/env python3
"""Run B4 on the LuST trace env and emit a Tier-2 controller-migration schedule."""
from __future__ import annotations
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "mn_wifi"))
from trace_env import TraceSDVNEnv
from b4_policy import B4Policy

ap = argparse.ArgumentParser()
ap.add_argument("--loads", required=True)
ap.add_argument("--policy", required=True)
ap.add_argument("--output", required=True)
ap.add_argument("--seed", type=int, default=100)
ap.add_argument("--tick-seconds", type=float, default=0.2)
args = ap.parse_args()

policy = B4Policy(args.policy)
env = TraceSDVNEnv(args.loads, target_util=0.95, seed=args.seed)
obs = env.reset()
events = []
done = False
while not done:
    action = policy.act(obs)
    if action:
        mig = obs["action_map"][action]
        if mig is not None:
            s, j = mig
            events.append({
                "tick": int(env.t),
                "time_s": round(env.t * args.tick_seconds, 3),
                "ap_index": int(s),
                "from_ctrl": int(env.last_ctrl[s]),
                "to_ctrl": int(j),
                "action": int(action),
            })
    obs, _, done, _ = env.step(action)
out = {
    "loads": args.loads,
    "policy": args.policy,
    "seed": args.seed,
    "tick_seconds": args.tick_seconds,
    "n_events": len(events),
    "events": events,
}
pathlib.Path(args.output).write_text(json.dumps(out, indent=2) + "\n")
print("wrote", args.output, "events", len(events))
