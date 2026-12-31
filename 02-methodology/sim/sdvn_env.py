"""SDVN control-plane load-balancing environment (tier 1: abstract discrete tick).

Implements the frozen spec in 02-methodology/env-spec-2026-09-19.md:
K controllers, R RSUs (data-plane switches) partitioned across controllers,
V vehicles moving on a ring road, nearest-RSU association with hysteresis,
handover registration bursts, Poisson control-plane demand, M/M/1-style
controller queues, and a switch-migration actuator with cost + cooldown.

Deterministic: every run is reproducible from Config.seed.

Usage:
    cfg = Config(vehicles=300, ticks=1800)
    env = SDVNEnv(cfg)
    obs = env.reset()
    for _ in range(cfg.ticks):
        obs, r, done, info = env.step(0)
    print(env.metrics())
"""
from __future__ import annotations

import json
import math
from collections import deque
from dataclasses import dataclass, field, asdict
from typing import Any

import numpy as np


@dataclass
class Config:
    # topology
    K: int = 3                 # controllers
    R: int = 15                # RSUs / switches
    vehicles: int = 300
    road_len: float = 3000.0   # metres, circular road
    # mobility
    speed_mean: float = 13.0   # m/s (~47 km/h)
    speed_sd: float = 5.0
    hysteresis: float = 0.10   # re-associate only if >10% closer
    # demand
    per_vehicle_rate: float = 0.20   # control msgs / vehicle / tick (Poisson mean)
    handover_burst: float = 3.0      # extra msgs per handover event
    handover_induce_window: int = 1  # ticks after a handover that count as handover-induced
    handover_storm_threshold: float = 10.0  # handovers/tick that define a handover storm
    lead_time_horizon: int = 60      # max lookback for proactive migration lead time
    hotspot_rsus: int = 4            # how many RSUs sit in the demand hotspot
    hotspot_mult: float = 3.0        # their demand multiplier (spatial imbalance)
    moving_hotspot: bool = False     # shift the hotspot block around the ring
    hotspot_move_every: int = 25     # ticks between one-RSU hotspot shifts
    platoon_corr: float = 0.0        # 0 = independent speed; 1 = platoon-shared speed
    platoon_size: int = 5            # vehicles per platoon when platoon_corr > 0
    platoon_spread: float = 25.0     # metres of initial spread within a platoon
    time_features: bool = False      # append phase sin/cos to flat observations
    phase_period: int = 200          # ticks per time-phase cycle
    # controllers  (mu is derived from density unless mu_override is set)
    mu_override: float = 0.0   # 0 -> compute mu from target_util
    target_util: float = 0.80  # reference controller utilisation at mean demand
    capacity_mult: float = 2.0 # overload threshold = capacity_mult * mu
    overload_tau: int = 1       # consecutive ticks above threshold before an event
    queue_cap_mult: float = 4.0 # hard queue cap = queue_cap_mult * mu; overflow counts as packet loss
    mu: float = 45.0           # service rate (msgs/tick) - set in reset()
    capacity: float = 120.0    # queue length that counts as "overloaded" - set in reset()
    since_mig_clip: float = 100.0  # bound for ticks-since-migration observation
    # actuator
    mig_cost_msg: float = 4.0
    mig_cost_sync: float = 0.06   # per unit of in-flight state transferred
    migration_blackout: int = 0    # ticks of reduced service on target after migration
    blackout_service_mult: float = 0.5  # target service capacity during blackout
    migration_blackout_ms: float = 0.0  # sub-second pause fraction on migration tick
    cooldown: int = 30         # ticks before the same switch may move again
    s_cand: int = 3           # most-loaded switches exposed as action candidates
    full_action_set: bool = False  # expose all R RSUs instead of top s_cand hottest
    # reward
    w_jain: float = 1.0
    w_cost: float = 0.05
    w_overload: float = 0.5
    w_remig: float = 0.5
    # observation
    window: int = 8            # ticks stacked per feature
    telemetry_dropout: float = 0.0   # p(drop) for neighbour telemetry blocks
    # run
    ticks: int = 3600
    seed: int = 0

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1)


@dataclass
class StepInfo:
    overload_events: int = 0
    overload_onset: list[int] = field(default_factory=list)
    migrations: int = 0
    migration_cost: float = 0.0
    remigrations: int = 0


class SDVNEnv:
    """Discrete-tick SDVN control-plane load-balancing environment."""

    #: per-controller observation block layout (documented for the agent)
    OBS_FIELDS = ["queue", "arrival_ewma", "service_rate", "overload_flag",
                  "vehicles_in_zone", "handover_in_rate", "ticks_since_migration"]

    def __init__(self, cfg: Config | None = None):
        self.cfg = cfg or Config()
        c = self.cfg
        if c.R % c.K:
            raise ValueError("R must be divisible by K")
        self.rng = np.random.default_rng(c.seed)
        self.rng_init = np.random.default_rng([c.seed, 0])
        self.rng_arrivals = np.random.default_rng([c.seed, 1])
        self.rng_telemetry = np.random.default_rng([c.seed, 2])
        self.rng_policy = np.random.default_rng([c.seed, 3])
        self.rsu_pos = np.linspace(0, c.road_len, c.R, endpoint=False)
        self.rsu_ctrl = np.repeat(np.arange(c.K), c.R // c.K)      # controller of each RSU
        # spatial demand heterogeneity: one contiguous hotspot block
        self.rsu_weight = self._hotspot_weights(0)
        self.reset()

    def _hotspot_weights(self, t: int) -> np.ndarray:
        c = self.cfg
        w = np.ones(c.R)
        h = min(c.hotspot_rsus, c.R)
        if c.moving_hotspot:
            center = (int(t) // max(c.hotspot_move_every, 1)) % c.R
        else:
            center = c.R // 2
        start = (center - h // 2) % c.R
        idx = (start + np.arange(h)) % c.R
        w[idx] = c.hotspot_mult
        return w

    def _update_hotspot(self) -> None:
        if self.cfg.moving_hotspot:
            self.rsu_weight = self._hotspot_weights(self.t)

    # ---------------------------------------------------------------- mechanics
    def reset(self, reseed: bool = True) -> dict[str, Any]:
        c = self.cfg
        self.t = 0
        if reseed:
            self.rng_init = np.random.default_rng([c.seed, 0])
            self.rng_arrivals = np.random.default_rng([c.seed, 1])
            self.rng_telemetry = np.random.default_rng([c.seed, 2])
            self.rng_policy = np.random.default_rng([c.seed, 3])
            self.rng = self.rng_policy
        self.rsu_weight = self._hotspot_weights(0)
        # service rate sized from mean demand plus expected handover burst load
        base_demand = c.vehicles * c.per_vehicle_rate * float(self.rsu_weight.mean())
        spacing = c.road_len / c.R
        expected_handovers = c.vehicles * (c.speed_mean / max(spacing, 1e-9))
        mean_demand = base_demand + expected_handovers * c.handover_burst
        c.mu = c.mu_override if c.mu_override > 0 else mean_demand / (c.target_util * c.K)
        c.capacity = c.capacity_mult * c.mu
        if c.platoon_corr > 0.0 and c.platoon_size > 1:
            groups = np.arange(c.vehicles) // c.platoon_size
            n_groups = int(groups.max()) + 1
            centers = self.rng_init.uniform(0, c.road_len, n_groups)
            self.veh_pos = (centers[groups] + self.rng_init.normal(0, c.platoon_spread, c.vehicles)) % c.road_len
            group_offset = self.rng_init.normal(0, c.speed_sd, n_groups)
            indiv_offset = self.rng_init.normal(0, c.speed_sd, c.vehicles)
            rho = float(np.clip(c.platoon_corr, 0.0, 1.0))
            speed = c.speed_mean + rho * group_offset[groups] + math.sqrt(max(0.0, 1.0 - rho * rho)) * indiv_offset
            self.veh_speed = np.clip(speed, 1.0, None)
        else:
            self.veh_pos = self.rng_init.uniform(0, c.road_len, c.vehicles)
            self.veh_speed = np.clip(self.rng_init.normal(c.speed_mean, c.speed_sd, c.vehicles), 1.0, None)
        self.assoc = self._nearest_rsu(self.veh_pos)
        self.queue = np.zeros(c.K)
        self.arrival_ewma = np.zeros(c.K)
        self.last_lam = np.zeros(c.K)
        self.service_credit = np.zeros(c.K, dtype=float)
        self.pending_migration_load = np.zeros(c.K, dtype=float)
        self.zone_veh = np.zeros(c.R, dtype=int)
        self.handover_in = np.zeros(c.K)          # handovers into each controller this tick
        self.handover_rate = np.zeros(c.K)        # ewma
        self.handover_total = 0                   # integer vehicle handovers
        self.handover_hist: list[float] = []
        self.last_handover_tick = -10 ** 6
        self.last_migration_tick = -10 ** 6
        self.handover_induced_migrations = 0
        self.lead_time_values: list[int] = []
        self.handover_storm_ticks = 0
        self.handover_storm_jain_sum = 0.0
        self.since_mig = np.full(c.R, 10 ** 6, dtype=float)   # ticks since each RSU moved
        self.request_queues = [deque() for _ in range(c.K)]
        self.response_times: list[float] = []
        self.overload_streak = np.zeros(c.K, dtype=int)
        self.blackout_remaining = np.zeros(c.K, dtype=int)
        self.blackout_ms_remaining = np.zeros(c.K, dtype=float)
        self.blackout_ticks = 0
        self.blackout_exposure_ms = 0.0
        self.last_mig_tick = np.full(c.R, -10 ** 6, dtype=float)  # for re-migration detection
        self._last_remig = False
        self.last_ctrl = self.rsu_ctrl.copy()     # current owner of each RSU
        self.overload_prev = np.zeros(c.K, dtype=bool)
        self.overload_event_active = np.zeros(c.K, dtype=bool)
        self.drops = 0.0
        self.reward_sum = 0.0
        self.arrivals_total = 0.0
        self.served_total = 0.0
        self.overload_ticks = 0
        self.max_queue_hist: list[float] = []
        self.latencies: list[float] = []
        self.jain_hist: list[float] = []
        self.jain_base_hist: list[float] = []
        self.queue_jain_hist: list[float] = []
        self.load_util_hist: list[float] = []
        self.cost_hist: list[float] = []
        self.history: list[np.ndarray] = []       # per-tick per-controller feature rows
        self._obs_action_table: list[tuple[int, int] | None] | None = None
        self.overload_onset: list[int] = []
        self.migrations = 0
        self.migration_cost = 0.0
        self.remigrations = 0
        self.trace: list[int] = []
        return self._obs()

    def _nearest_rsu(self, pos: np.ndarray) -> np.ndarray:
        d = np.abs(pos[:, None] - self.rsu_pos[None, :])
        d = np.minimum(d, self.cfg.road_len - d)          # circular distance
        return np.argmin(d, axis=1)

    def _dist_to(self, idx: int, pos: np.ndarray) -> np.ndarray:
        d = np.abs(pos - self.rsu_pos[idx])
        return np.minimum(d, self.cfg.road_len - d)

    def _mobility(self) -> None:
        c = self.cfg
        self.veh_pos = (self.veh_pos + self.veh_speed) % c.road_len
        target = self._nearest_rsu(self.veh_pos)
        # hysteresis: keep the old RSU unless the new one is clearly closer
        moved = target != self.assoc
        if moved.any():
            cur_d = self._dist_to_many(self.assoc[moved], self.veh_pos[moved])
            new_d = self._dist_to_many(target[moved], self.veh_pos[moved])
            keep = new_d > (1.0 - c.hysteresis) * cur_d
            target[moved] = np.where(keep, self.assoc[moved], target[moved])
        self.handover_in = np.zeros(c.K)
        changed = target != self.assoc
        if changed.any():
            new_ctrl = self.last_ctrl[target[changed]]
            np.add.at(self.handover_in, new_ctrl, 1)
            self.handover_total += int(changed.sum())
            self.last_handover_tick = self.t
        self.assoc = target

    def _dist_to_many(self, idx: np.ndarray, pos: np.ndarray) -> np.ndarray:
        d = np.abs(pos - self.rsu_pos[idx])
        return np.minimum(d, self.cfg.road_len - d)

    def _demand(self) -> np.ndarray:
        c = self.cfg
        self.zone_veh = np.bincount(self.assoc, minlength=c.R)
        lam_rsu = self.zone_veh * c.per_vehicle_rate * self.rsu_weight
        # handover registration bursts land on the receiving controller
        burst = self.handover_in.astype(float) * c.handover_burst
        owner = self.last_ctrl                                  # RSU -> controller now
        lam_ctrl = np.bincount(owner, weights=lam_rsu, minlength=c.K) + burst
        self.handover_rate = 0.7 * self.handover_rate + 0.3 * self.handover_in
        return lam_ctrl

    def _serve_and_queue(self, lam: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Generate, queue, serve, and timestamp control-plane requests.

        A request's response time is measured from its arrival tick until the
        service tick that removes it from the queue. The queue length remains a
        float-compatible public state, but request timestamps provide the
        latency metric instead of treating queue length as latency.
        """
        c = self.cfg
        arrivals = self.rng_arrivals.poisson(np.maximum(lam, 0.0))
        qmax = max(1, int(math.floor(c.queue_cap_mult * c.mu)))
        for k, count in enumerate(arrivals.astype(int)):
            capacity = c.mu
            if self.blackout_remaining[k] > 0:
                capacity = c.mu * c.blackout_service_mult
                self.blackout_ticks += 1
                self.blackout_remaining[k] -= 1
            elif self.blackout_ms_remaining[k] > 0:
                frac = min(1.0, self.blackout_ms_remaining[k] / 1000.0)
                capacity = c.mu * (1.0 - frac)
                self.blackout_exposure_ms += frac * 1000.0
                self.blackout_ms_remaining[k] = max(0.0, self.blackout_ms_remaining[k] - 1000.0)
            self.service_credit[k] += capacity
            service = int(math.floor(self.service_credit[k]))
            self.request_queues[k].extend([self.t] * int(count))
            served = min(len(self.request_queues[k]), service)
            for _ in range(served):
                arrived_at = self.request_queues[k].popleft()
                self.response_times.append(float(self.t + 1 - arrived_at))
            self.served_total += float(served)
            if len(self.request_queues[k]) == 0:
                self.service_credit[k] = 0.0
            else:
                self.service_credit[k] = max(0.0, self.service_credit[k] - served)
            overflow = max(0, len(self.request_queues[k]) - qmax)
            for _ in range(overflow):
                self.request_queues[k].pop()
            self.drops += float(overflow)
            self.queue[k] = float(len(self.request_queues[k]))
        self.arrivals_total += float(arrivals.sum())
        lat = self.queue / max(c.mu, 1e-9)
        self.latencies.extend(lat.tolist())
        return arrivals, lat

    def _record_overload(self) -> np.ndarray:
        """Record an overload event after ``overload_tau`` consecutive ticks."""
        c = self.cfg
        overload = self.queue > c.capacity
        self.overload_ticks += int(overload.sum())
        self.overload_streak = np.where(overload, self.overload_streak + 1, 0)
        persistent = self.overload_streak >= c.overload_tau
        newly = persistent & ~self.overload_event_active
        for k in np.flatnonzero(newly):
            self.overload_onset.append(self.t)
            delta = self.t - self.last_migration_tick
            if self.last_migration_tick >= 0 and 0 <= delta <= c.lead_time_horizon:
                self.lead_time_values.append(int(delta))
        self.overload_event_active = persistent
        self.overload_prev = overload
        return overload

    def _jain(self, x: np.ndarray) -> float:
        x = np.asarray(x, dtype=float)
        s = x.sum()
        if s <= 0:
            return 1.0
        return float(x.sum() ** 2 / (len(x) * (x ** 2).sum()))

    # ------------------------------------------------------------------ actuator
    def _candidate_switches(self) -> list[int]:
        """Return the top candidate switches owned by the hottest controller."""
        c = self.cfg
        switch_load = np.array([self._rsu_load_est(r) for r in range(c.R)])
        controller_load = self.queue
        hottest = int(np.argmax(controller_load))
        owned = np.flatnonzero(self.last_ctrl == hottest)
        ordered = sorted(owned.tolist(), key=lambda s: (-switch_load[s], s))
        return ordered[: c.s_cand]

    def _action_table(self) -> list[tuple[int, int] | None]:
        """Map fixed action slots to migrations; slot 0 is always no-op."""
        table: list[tuple[int, int] | None] = [None] * self.action_dim()
        slot = 1
        targets = range(self.cfg.K)
        switches = range(self.cfg.R) if self.cfg.full_action_set else self._candidate_switches()
        for switch in switches:
            for target in targets:
                if target == self.last_ctrl[switch]:
                    continue
                table[slot] = (int(switch), int(target))
                slot += 1
        return table

    def legal_actions(self) -> list[tuple[int, int]]:
        """Return valid migrations while preserving fixed action-slot ordering."""
        table = self._action_table()
        mask = self.action_mask(table)
        return [
            table[i] for i in range(1, len(table))
            if mask[i] and table[i] is not None
        ]  # type: ignore[misc]

    def action_id_for(self, switch: int, target: int) -> int:
        """Return the current fixed-slot ID for a candidate migration."""
        table = self._action_table()
        try:
            return table.index((int(switch), int(target)))
        except ValueError as exc:
            raise ValueError("migration is not in the current candidate table") from exc

    def action_to_migration(
        self, action: int, table: list[tuple[int, int] | None] | None = None
    ) -> tuple[int, int] | None:
        """Decode an action using the fixed table for the current observation."""
        if not (0 <= action < self.action_dim()):
            raise ValueError(f"action must be in [0, {self.action_dim() - 1}]")
        return (table or self._action_table())[action]

    def action_mask(
        self, table: list[tuple[int, int] | None] | None = None
    ) -> np.ndarray:
        """Return a fixed-length mask; cooldown only disables a slot."""
        table = table or self._action_table()
        mask = np.zeros(self.action_dim(), dtype=bool)
        mask[0] = True
        for action, migration in enumerate(table[1:], start=1):
            if migration is None:
                continue
            switch, target = migration
            mask[action] = (
                target != self.last_ctrl[switch]
                and self.since_mig[switch] >= self.cfg.cooldown
            )
        return mask

    def _rsu_load_est(self, r: int) -> float:
        return float(self.zone_veh[r] * self.cfg.per_vehicle_rate * self.rsu_weight[r])

    def _apply_migration(self, switch: int, target: int) -> float:
        c = self.cfg
        src = int(self.last_ctrl[switch])
        if self.since_mig[switch] < c.cooldown:
            return 0.0                                     # illegal -> no-op
        state = float(self.zone_veh[switch] * c.per_vehicle_rate * self.rsu_weight[switch])
        cost = c.mig_cost_msg + c.mig_cost_sync * state
        remig = (self.t - self.last_mig_tick[switch]) < 2 * c.cooldown
        self.last_ctrl[switch] = target
        self.since_mig[switch] = 0
        self.last_mig_tick[switch] = self.t
        self.last_migration_tick = self.t
        if self.t - self.last_handover_tick <= c.handover_induce_window:
            self.handover_induced_migrations += 1
        if c.migration_blackout > 0:
            self.blackout_remaining[target] = max(
                self.blackout_remaining[target], c.migration_blackout
            )
        if c.migration_blackout_ms > 0:
            self.blackout_ms_remaining[target] = max(
                self.blackout_ms_remaining[target], c.migration_blackout_ms
            )
        self.migrations += 1
        self.migration_cost += cost
        self.pending_migration_load[target] += cost
        self.remigrations += int(remig)
        self._last_remig = bool(remig)
        return cost

    # ------------------------------------------------------------------- RL API
    def obs_dim(self) -> int:
        return (self.cfg.window * self.cfg.K * len(self.OBS_FIELDS) + self.cfg.K
                + (2 if self.cfg.time_features else 0))

    def action_dim(self) -> int:
        n_switches = self.cfg.R if self.cfg.full_action_set else self.cfg.s_cand
        return 1 + n_switches * (self.cfg.K - 1)

    def _features(self) -> np.ndarray:
        """[K, F] instantaneous per-controller features."""
        c = self.cfg
        feats = np.zeros((c.K, len(self.OBS_FIELDS)))
        feats[:, 0] = self.queue
        feats[:, 1] = self.arrival_ewma
        feats[:, 2] = c.mu
        feats[:, 3] = (self.queue > c.capacity).astype(float)
        zone_by_ctrl = np.bincount(self.last_ctrl, weights=self.zone_veh, minlength=c.K)
        feats[:, 4] = zone_by_ctrl
        feats[:, 5] = self.handover_rate
        feats[:, 6] = [np.min(self.since_mig[self.last_ctrl == k]) if (self.last_ctrl == k).any() else c.since_mig_clip
                       for k in range(c.K)]
        feats[:, 6] = np.minimum(feats[:, 6], c.since_mig_clip)
        return feats

    def _obs(self) -> dict[str, Any]:
        c = self.cfg
        row = self._features()
        self.history.append(row)
        self.history = self.history[-c.window:]
        win = np.zeros((c.window, c.K, len(self.OBS_FIELDS)))
        win[-len(self.history):] = np.stack(self.history)
        mask = np.ones(c.K)
        if c.telemetry_dropout > 0:
            mask = (self.rng_telemetry.random(c.K) > c.telemetry_dropout).astype(float)
            mask[0] = 1.0                                   # self-telemetry never drops
        obs = win * mask[None, :, None]
        action_map = self._action_table()
        self._obs_action_table = action_map
        scales = np.array([
            max(c.queue_cap_mult * c.mu, 1.0),
            max(c.mu, 1.0),
            max(c.mu, 1.0),
            1.0,
            max(float(c.vehicles), 1.0),
            max(2.0 * c.handover_burst, 1.0),
            max(c.since_mig_clip, 1.0),
        ], dtype=np.float32)
        norm = obs / scales[None, None, :]
        time_features = np.zeros(0, dtype=np.float32)
        if c.time_features:
            phase = (float(self.t % max(c.phase_period, 1)) / max(c.phase_period, 1))
            time_features = np.array([
                math.sin(2.0 * math.pi * phase),
                math.cos(2.0 * math.pi * phase),
            ], dtype=np.float32)
        base = np.concatenate([obs.reshape(-1), mask, time_features]).astype(np.float32)
        norm_base = np.concatenate([norm.reshape(-1), mask, time_features]).astype(np.float32)
        return {"window": obs.astype(np.float32),          # [window, K, F]
                "mask": mask.astype(np.float32),           # [K]
                "time_features": time_features,
                "flat": base,
                "flat_norm": norm_base,
                "legal": self.legal_actions(),
                "action_map": action_map,
                "action_mask": self.action_mask(action_map)}

    def step(self, action: int):
        c = self.cfg
        self._update_hotspot()
        table = self._obs_action_table if self._obs_action_table is not None else self._action_table()
        cost = 0.0
        action_valid = bool(0 <= action < self.action_dim() and self.action_mask(table)[action])
        migration = self.action_to_migration(action, table) if 0 <= action < self.action_dim() else None
        if action_valid and migration is not None:
            s, j = migration
            cost = self._apply_migration(s, j)
            self.trace.append(action)
        self.since_mig += 1

        self._mobility()
        self.handover_hist.append(float(self.handover_in.sum()))
        lam = self._demand()
        lam_base = lam.copy()
        lam = lam_base + self.pending_migration_load
        self.last_lam = lam.copy()
        self.pending_migration_load[:] = 0.0
        arrivals, lat = self._serve_and_queue(lam)
        self.arrival_ewma = 0.7 * self.arrival_ewma + 0.3 * arrivals

        overload = self._record_overload()
        self.max_queue_hist.append(float(self.queue.max()))

        queue_jain = self._jain(self.queue + 1e-9)
        self.queue_jain_hist.append(queue_jain)
        jain = self._jain(lam + 1e-9)
        self.jain_base_hist.append(self._jain(lam_base + 1e-9))
        self.load_util_hist.append(float(lam.max() / max(c.mu, 1e-9)))
        self.jain_hist.append(jain)
        self.cost_hist.append(cost)
        if float(self.handover_in.sum()) >= c.handover_storm_threshold:
            self.handover_storm_ticks += 1
            self.handover_storm_jain_sum += jain
        rew = -(c.w_jain * (1.0 - jain)
                + c.w_cost * cost
                + c.w_overload * float(overload.sum())
                + c.w_remig * (1.0 if self._last_remig else 0.0))
        self._last_remig = False
        self.reward_sum += float(rew)
        self.t += 1
        done = self.t >= c.ticks
        info = {"t": self.t, "queue": self.queue.copy(), "jain": jain, "cost": cost,
                "overload": overload.sum(), "legal": len(self.legal_actions()),
                "action_valid": action_valid, "reward": rew}
        return self._obs(), float(rew), done, info

    # ------------------------------------------------------------------ reporting
    def metrics(self) -> dict[str, float]:
        response = np.array(self.response_times) if self.response_times else np.zeros(1)
        jain = np.array(self.jain_hist) if self.jain_hist else np.zeros(1)
        lead = np.array(self.lead_time_values) if self.lead_time_values else np.zeros(1)
        storm_jain = (
            self.handover_storm_jain_sum / self.handover_storm_ticks
            if self.handover_storm_ticks else 0.0
        )
        handovers = np.array(self.handover_hist) if self.handover_hist else np.zeros(1)
        handover_mean = float(handovers.mean())
        handover_fano = float(handovers.var() / handover_mean) if handover_mean > 0 else 0.0
        maxq = np.array(self.max_queue_hist) if self.max_queue_hist else np.zeros(1)
        load_util = np.array(self.load_util_hist) if self.load_util_hist else np.zeros(1)
        realized_util = self.arrivals_total / max(1.0, self.cfg.K * self.cfg.mu * max(1, len(self.jain_hist)))
        return {
            "jain_mean": float(jain.mean()),
            "jain_load_excl_migration_mean": float(np.mean(self.jain_base_hist)) if self.jain_base_hist else 0.0,
            "queue_jain_mean": float(np.mean(self.queue_jain_hist)) if self.queue_jain_hist else 0.0,
            "jain_p05": float(np.percentile(jain, 5)),
            "p95_latency": float(np.percentile(response, 95)),
            "response_time_mean": float(response.mean()),
            "response_time_p50": float(np.percentile(response, 50)),
            "overload_events": float(len(self.overload_onset)),
            "overload_ticks": float(self.overload_ticks),
            "overload_tick_fraction": float(self.overload_ticks / max(1, len(self.jain_hist) * self.cfg.K)),
            "max_queue_mean": float(maxq.mean()),
            "max_queue_p95": float(np.percentile(maxq, 95)),
            "max_queue_over_mu_mean": float(maxq.mean() / max(self.cfg.mu, 1e-9)),
            "max_controller_load_ratio_mean": float(load_util.mean()),
            "max_controller_load_ratio_p95": float(np.percentile(load_util, 95)),
            "realized_utilization": float(realized_util),
            "blackout_ticks": float(self.blackout_ticks),
            "blackout_exposure_ms": float(self.blackout_exposure_ms),
            "migrations": float(self.migrations),
            "migration_cost": float(self.migration_cost),
            "remigrations": float(self.remigrations),
            "handover_total": float(self.handover_total),
            "handover_per_tick_mean": handover_mean,
            "handover_fano": handover_fano,
            "handover_p95_per_tick": float(np.percentile(handovers, 95)),
            "handover_induced_migrations": float(self.handover_induced_migrations),
            "handover_induced_migration_rate": float(
                self.handover_induced_migrations / max(self.migrations, 1)
            ),
            "lead_time_events": float(len(self.lead_time_values)),
            "lead_time_mean": float(lead.mean()) if self.lead_time_values else 0.0,
            "lead_time_p95": float(np.percentile(lead, 95)) if self.lead_time_values else 0.0,
            "handover_storm_ticks": float(self.handover_storm_ticks),
            "handover_storm_jain_mean": float(storm_jain),
            "handover_storm_imbalance_mean": float(1.0 - storm_jain) if self.handover_storm_ticks else 0.0,
            "packet_loss_rate": float(self.drops / max(self.arrivals_total, 1.0)),
            "drops": float(self.drops),
            "offered_requests": float(self.arrivals_total),
            "served_requests": float(self.served_total),
            "served_fraction": float(self.served_total / max(self.arrivals_total, 1.0)),
            "queue_remaining": float(sum(len(q) for q in self.request_queues)),
            "accounting_residual": float(
                self.arrivals_total - self.served_total - self.drops
                - sum(len(q) for q in self.request_queues)
            ),
        }
