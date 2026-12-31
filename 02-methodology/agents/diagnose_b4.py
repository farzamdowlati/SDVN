#!/usr/bin/env python3
"""Diagnose B4: action histogram + B1 behavior cloning with/without RSU loads."""
from __future__ import annotations
import json
import pathlib
import sys
import numpy as np
import torch
from torch import nn

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "agents"))
sys.path.insert(0, str(ROOT / "mn_wifi"))
from baselines import GreedyBudgetPolicy
from trace_env import TraceSDVNEnv
from b4_policy import B4Policy

LOAD = ROOT / "realmap/data/lust_28800_175s_loads.json"
CKPT = ROOT / "mn_wifi/trace_b4_seed0.pt"
OUT = ROOT / "realmap/data/b4_diagnosis.json"


def expert_action(env, obs):
    p = GreedyBudgetPolicy(2)
    return p(env, obs)


def collect_episode(seed, aug=False):
    env = TraceSDVNEnv(LOAD, target_util=0.95, seed=seed)
    obs = env.reset()
    done = False
    xs, ys, masks = [], [], []
    while not done:
        x = np.asarray(obs["flat_norm"], dtype=np.float32)
        if aug:
            # top-3 candidate RSU loads, normalized by mu
            cand = [s for a, m in enumerate(obs["action_map"]) if a and m is not None
                    for s in [m[0]]]
            uniq = list(dict.fromkeys(cand))[:3]
            loads = [env._rsu_load_est(r) / max(env.cfg.mu, 1e-9) for r in uniq]
            loads += [0.0] * (3 - len(loads))
            x = np.concatenate([x, np.asarray(loads, dtype=np.float32)])
        a = expert_action(env, obs)
        xs.append(x); ys.append(a); masks.append(obs["action_mask"].copy())
        obs, _, done, _ = env.step(a)
    return np.stack(xs), np.asarray(ys), np.stack(masks)


def eval_policy(net, aug, seeds):
    rows = []
    for seed in seeds:
        env = TraceSDVNEnv(LOAD, target_util=0.95, seed=seed)
        obs = env.reset(); done = False
        while not done:
            x = np.asarray(obs["flat_norm"], dtype=np.float32)
            if aug:
                cand = [s for a, m in enumerate(obs["action_map"]) if a and m is not None
                        for s in [m[0]]]
                uniq = list(dict.fromkeys(cand))[:3]
                loads = [env._rsu_load_est(r) / max(env.cfg.mu, 1e-9) for r in uniq]
                loads += [0.0] * (3 - len(loads))
                x = np.concatenate([x, np.asarray(loads, dtype=np.float32)])
            with torch.no_grad():
                q = net(torch.from_numpy(x).unsqueeze(0)).squeeze(0).numpy()
            q = np.where(obs["action_mask"], q, -1e9)
            a = int(np.argmax(q))
            obs, _, done, _ = env.step(a)
        rows.append(env.metrics())
    return {k: round(float(np.mean([r[k] for r in rows])), 4)
            for k in ("jain_mean", "served_fraction", "migrations", "queue_jain_mean")}


def train_bc(X, y):
    torch.manual_seed(0)
    net = nn.Sequential(nn.Linear(X.shape[1], 64), nn.ReLU(),
                        nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 7))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    counts = np.bincount(y, minlength=7).astype(float)
    weights = np.where(counts > 0, (len(y) / (7.0 * np.maximum(counts, 1.0))) ** 0.5, 0.0)
    lossf = nn.CrossEntropyLoss(weight=torch.tensor(weights, dtype=torch.float32))
    Xt = torch.from_numpy(X); yt = torch.from_numpy(y.astype(np.int64))
    for _ in range(300):
        opt.zero_grad(); loss = lossf(net(Xt), yt); loss.backward(); opt.step()
    with torch.no_grad():
        pred = net(Xt).argmax(1).numpy()
        acc = float((pred == y).mean())
        nz = y != 0
        nz_acc = float((pred[nz] == y[nz]).mean()) if nz.any() else 0.0
    return net, acc, nz_acc


def main():
    out = {}
    # A: action histogram
    p = B4Policy(str(ROOT / "mn_wifi/trace_b4_seed0_policy.json"))
    acts = []
    for seed in (100, 101, 102, 103, 104):
        env = TraceSDVNEnv(LOAD, target_util=0.95, seed=seed); obs = env.reset(); done = False
        hist = np.zeros(7, dtype=int)
        while not done:
            a = p.act(obs); hist[a] += 1; acts.append(a)
            obs, _, done, _ = env.step(a)
        out.setdefault("b4_hist_by_seed", {})[str(seed)] = hist.tolist()
    out["b4_hist_total"] = np.bincount(acts, minlength=7).tolist()
    out["b4_noop_fraction"] = float(np.mean(np.asarray(acts) == 0))

    # B: behavior cloning current obs vs augmented
    for aug in (False, True):
        Xs, ys = [], []
        for seed in range(10):
            X, y, _ = collect_episode(seed, aug=aug)
            Xs.append(X); ys.append(y)
        X = np.concatenate(Xs); y = np.concatenate(ys)
        net, acc, nz_acc = train_bc(X, y)
        out[f"bc_{'aug' if aug else 'current'}"] = {
            "n": int(len(y)), "train_accuracy": round(acc, 4),
            "train_nonzero_accuracy": round(nz_acc, 4),
            "eval": eval_policy(net, aug=aug, seeds=[100, 101, 102, 103, 104]),
            "label_hist": np.bincount(y, minlength=7).tolist(),
        }
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
