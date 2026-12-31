#!/usr/bin/env python3
"""Export the B4 trace checkpoint to portable JSON/numpy weights."""
from __future__ import annotations
import argparse
import json
import pathlib
import numpy as np
import torch

ap = argparse.ArgumentParser()
ap.add_argument("--checkpoint", required=True)
ap.add_argument("--output", required=True)
args = ap.parse_args()

payload = torch.load(args.checkpoint, weights_only=False)
sd = {k: v.detach().cpu().numpy().tolist() for k, v in payload["state_dict"].items()}
out = {
    "state_dim": int(payload["state_dim"]),
    "action_dim": int(payload["action_dim"]),
    "hidden": int(payload["config"]["hidden"]),
    "seed": int(payload["config"]["seed"]),
    "layers": [
        {"weight": sd["net.0.weight"], "bias": sd["net.0.bias"]},
        {"weight": sd["net.2.weight"], "bias": sd["net.2.bias"]},
        {"weight": sd["net.4.weight"], "bias": sd["net.4.bias"]},
    ],
}
pathlib.Path(args.output).write_text(json.dumps(out) + "\n")

# verify NumPy forward matches torch
rng = np.random.default_rng(0)
x = rng.normal(size=(5, out["state_dim"])).astype(np.float32)
w = torch.load(args.checkpoint, weights_only=False)
agent_net = torch.nn.Sequential(
    torch.nn.Linear(out["state_dim"], out["hidden"]), torch.nn.ReLU(),
    torch.nn.Linear(out["hidden"], out["hidden"]), torch.nn.ReLU(),
    torch.nn.Linear(out["hidden"], out["action_dim"]),
)
agent_net.load_state_dict({k.replace("net.", "", 1): v for k, v in w["state_dict"].items()})
t = agent_net(torch.from_numpy(x)).detach().numpy()
y = x
for layer in out["layers"][:-1]:
    W = np.asarray(layer["weight"], dtype=np.float32)
    b = np.asarray(layer["bias"], dtype=np.float32)
    y = np.maximum(0.0, y @ W.T + b)
last = out["layers"][-1]
y = y @ np.asarray(last["weight"], dtype=np.float32).T + np.asarray(last["bias"], dtype=np.float32)
print("exported", args.output, "max_abs_diff", float(np.max(np.abs(t - y))))
