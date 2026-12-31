#!/usr/bin/env python3
"""Pure-NumPy inference for the exported B4 Q-network."""
from __future__ import annotations
import json
import numpy as np


class B4Policy:
    def __init__(self, path: str):
        d = json.loads(open(path).read())
        self.layers = [
            (np.asarray(layer["weight"], dtype=np.float32),
             np.asarray(layer["bias"], dtype=np.float32))
            for layer in d["layers"]
        ]
        self.input_dim = int(d["state_dim"])
        self.action_dim = int(d["action_dim"])

    def q_values(self, state) -> np.ndarray:
        y = np.asarray(state, dtype=np.float32)
        for i, (w, b) in enumerate(self.layers):
            y = y @ w.T + b
            if i < len(self.layers) - 1:
                y = np.maximum(0.0, y)
        return y

    def act(self, obs) -> int:
        mask = np.asarray(obs["action_mask"], dtype=bool)
        if not mask.any():
            return 0
        q = self.q_values(obs.get("flat_norm", obs.get("flat")))
        q = np.where(mask, q, -1.0e9)
        return int(np.argmax(q))
