#!/usr/bin/env python3
"""Sol test: B1 restricted to B4 legal actions vs B4, discounted-return decomposition."""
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
OUT = ROOT / "realmap/data/b1_restricted_vs_b4.json"


def full_b1_choice(env):
    c = env.cfg
    switch_load = np.array([env._rsu_load_est(r) for r in range(c.R)], dtype=float)
    load = np.bincount(env.last_ctrl, weights=switch_load, minlength=c.K)
    before = load.max() - load.min()
    best, best_gain = None, 0.0
    for s in range(c.R):
        if env.since_mig[s] < c.cooldown:
            continue
        src = int(env.last_ctrl[s])
        for j in range(c.K):
            if j == src:
                continue
            trial = load.copy(); moved = switch_load[s]
            trial[src] -= moved; trial[j] += moved
            gain = before - (trial.max() - trial.min())
            if gain > best_gain:
                best, best_gain = (s, j), gain
    return best


def run(seed, policy_name, b4=None):
    env = TraceSDVNEnv(LOAD, target_util=0.95, seed=seed)
    obs = env.reset(); done = False
    gamma = 0.99
    ret = 0.0; comp = {"jain": 0.0, "cost": 0.0, "overload": 0.0, "remig": 0.0}
    excluded = 0; full_diff = 0; steps = 0
    while not done:
        if policy_name == "b4":
            a = b4.act(obs)
        else:
            full = full_b1_choice(env)
            legal = {m: i for i, m in enumerate(obs["action_map"])
                     if i and m is not None and obs["action_mask"][i]}
            if full is not None and full not in legal:
                excluded += 1
            a = b1_greedy(env, obs)
            if full is not None and full != obs["action_map"][a] and a:
                full_diff += 1
        obs, reward, done, info = env.step(a)
        w = gamma ** steps
        c = env.cfg
        cj = -c.w_jain * (1.0 - float(info["jain"]))
        cc = -c.w_cost * float(info["cost"])
        co = -c.w_overload * float(info["overload"])
        cr = float(reward) - (cj + cc + co)
        ret += w * float(reward)
        comp["jain"] += w * cj; comp["cost"] += w * cc
        comp["overload"] += w * co; comp["remig"] += w * cr
        steps += 1
    m = env.metrics()
    return {"seed": seed, "policy": policy_name, "return": ret, **comp,
            "jain_mean": m["jain_mean"], "migrations": m["migrations"],
            "served_fraction": m["served_fraction"],
            "excluded_full_b1_choices": excluded,
            "full_b1_differs_from_restricted_steps": full_diff}


def main():
    b4 = B4Policy(str(POLICY))
    rows = []
    for seed in (100, 101, 102, 103, 104):
        rows.append(run(seed, "b4", b4))
        rows.append(run(seed, "b1_restricted"))
    out = {"rows": rows, "paired": {}}
    for k in ("return", "jain", "cost", "overload", "remig", "jain_mean", "migrations",
              "served_fraction", "excluded_full_b1_choices"):
        b4v = np.array([r[k] for r in rows if r["policy"] == "b4"])
        b1v = np.array([r[k] for r in rows if r["policy"] == "b1_restricted"])
        d = b1v - b4v
        rng = np.random.default_rng(0)
        bs = rng.choice(d, size=(20000, len(d)), replace=True).mean(axis=1)
        out["paired"][k] = {
            "b4_mean": float(b4v.mean()),
            "b1_mean": float(b1v.mean()),
            "diff_b1_minus_b4": float(d.mean()),
            "diff_ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
        }
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out["paired"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
