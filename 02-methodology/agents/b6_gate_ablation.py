#!/usr/bin/env python3
"""Cheap B6 ablation: remove queue gate; compare with B6 and B4 on LuST 08:00."""
from __future__ import annotations
import json
import pathlib
import sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
sys.path.insert(0, str(ROOT / "mn_wifi"))
from trace_env import TraceSDVNEnv
from baselines import b6_marwein
from b4_policy import B4Policy

LOAD = ROOT / "realmap/data/lust_28800_175s_loads.json"
OUT = ROOT / "realmap/data/b6_gate_ablation.json"
POLICY = ROOT / "mn_wifi/trace_b4_seed0_policy.json"


def b6_no_gate(env, obs):
    c = env.cfg
    if env.t < c.window:
        return 0
    switch_load = np.array([env._rsu_load_est(r) for r in range(c.R)], dtype=float)
    load = np.bincount(env.last_ctrl, weights=switch_load, minlength=c.K)
    current_max = float(load.max())
    best, best_max = 0, current_max
    for action, migration in enumerate(obs["action_map"]):
        if action == 0 or migration is None or not obs["action_mask"][action]:
            continue
        s, j = migration
        trial = load.copy(); moved = switch_load[s]
        trial[env.last_ctrl[s]] -= moved; trial[j] += moved
        if float(trial.max()) < best_max - 1e-9:
            best, best_max = action, float(trial.max())
    return best


if __name__ == "__main__":
    b4 = B4Policy(str(POLICY))
    out = {"rows": [], "summary": {}}
    for name, fn in (("B6_marwein", None), ("B6_no_gate", b6_no_gate), ("B4_dqn", None)):
        rows = []
        for seed in (100, 101, 102, 103, 104):
            env = TraceSDVNEnv(LOAD, target_util=0.95, seed=seed)
            obs = env.reset(); done = False
            while not done:
                if name == "B6_marwein":
                    a = b6_marwein(env, obs)
                elif name == "B6_no_gate":
                    a = fn(env, obs)
                else:
                    a = b4.act(obs)
                obs, _, done, _ = env.step(a)
            m = env.metrics()
            rows.append({"seed": seed, "jain": m["jain_mean"],
                         "served": m["served_fraction"], "migs": m["migrations"],
                         "queue_jain": m["queue_jain_mean"]})
        out["summary"][name] = {k: round(float(np.mean([r[k] for r in rows])), 4)
                                for k in ("jain", "served", "migs", "queue_jain")}
        out["rows"].extend([{"policy": name, **r} for r in rows])
    # reward-sign sanity: higher Jain, fixed penalties -> less negative reward
    j1, j2 = 0.6, 0.9
    r1 = -(1.0 * (1 - j1) + 0.1)
    r2 = -(1.0 * (1 - j2) + 0.1)
    out["reward_sign_check"] = {"r_at_jain_0.6": r1, "r_at_jain_0.9": r2,
                                "higher_jain_is_higher_reward": r2 > r1}
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))
