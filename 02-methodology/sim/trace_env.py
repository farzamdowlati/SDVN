#!/usr/bin/env python3
"""Trace-backed SDVN tick environment for a real-map SUMO window."""
from __future__ import annotations

import json
import pathlib

import numpy as np

from sdvn_env import Config, SDVNEnv


class TraceSDVNEnv(SDVNEnv):
    def __init__(self, loads_path: str | pathlib.Path, target_util: float = 0.95, seed: int = 0):
        d = json.loads(pathlib.Path(loads_path).read_text())
        self.trace_counts = np.asarray(d["counts"], dtype=int)
        self.trace_handover = np.asarray(d["handover_in"], dtype=int)
        self.trace_rsu_ctrl = np.asarray(d["rsu_ctrl"], dtype=int)
        self.trace_ticks = d.get("ticks", list(range(len(self.trace_counts))))
        R = int(d["n_rsus"])
        K = int(d["n_controllers"])
        T = len(self.trace_counts)
        # size mu from trace demand at target utilization
        burst = float(np.mean(self.trace_handover.sum(axis=1))) * 3.0
        base = float(np.mean(self.trace_counts.sum(axis=1))) * 0.2
        mu = (base + burst) / (target_util * K)
        cfg = Config(R=R, K=K, ticks=T, vehicles=max(1, int(round(np.mean(self.trace_counts.sum(axis=1))))),
                     hotspot_rsus=0, hotspot_mult=1.0, mu_override=mu, seed=seed)
        super().__init__(cfg)

    def reset(self, reseed: bool = True):
        obs = super().reset(reseed)
        self.rsu_ctrl = self.trace_rsu_ctrl.copy()
        self.last_ctrl = self.rsu_ctrl.copy()
        self.rsu_weight = np.ones(self.cfg.R)
        self.zone_veh = self.trace_counts[min(self.t, len(self.trace_counts) - 1)].astype(int)
        return self._obs()

    def _mobility(self) -> None:
        ti = min(self.t, len(self.trace_handover) - 1)
        self.handover_in = self.trace_handover[ti].astype(float).copy()
        self.handover_total += int(self.handover_in.sum())

    def _demand(self) -> np.ndarray:
        ti = min(self.t, len(self.trace_counts) - 1)
        self.zone_veh = self.trace_counts[ti].astype(int)
        lam_rsu = self.zone_veh * self.cfg.per_vehicle_rate * self.rsu_weight
        burst = self.handover_in.astype(float) * self.cfg.handover_burst
        return np.bincount(self.last_ctrl, weights=lam_rsu, minlength=self.cfg.K) + burst
