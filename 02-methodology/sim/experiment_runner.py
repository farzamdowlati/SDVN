"""Manifest-driven, reproducible Tier-1 experiment runner."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from baselines import BASELINES
from sdvn_env import Config, SDVNEnv


def run_once(policy_name: str, config: dict[str, Any], seed: int) -> dict[str, Any]:
    """Run one policy/seed cell and return raw metrics plus provenance."""
    if policy_name not in BASELINES:
        raise ValueError(f"unknown policy: {policy_name}")
    values = dict(config)
    values["seed"] = seed
    env = SDVNEnv(Config(**values))
    obs = env.reset()
    done = False
    while not done:
        action = BASELINES[policy_name](env, obs)
        obs, _, done, _ = env.step(action)
    return {
        "policy": policy_name,
        "seed": seed,
        "config": values,
        **env.metrics(),
        "reward_sum": float(env.reward_sum),
    }


def run_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Run every policy/seed cell in a manifest in declared order."""
    required = {"base_config", "seeds", "policies"}
    missing = required - set(manifest)
    if missing:
        raise ValueError(f"manifest missing keys: {sorted(missing)}")
    unknown = set(manifest["policies"]) - set(BASELINES)
    if unknown:
        raise ValueError(f"unknown policies: {sorted(unknown)}")
    runs = [
        run_once(policy, manifest["base_config"], int(seed))
        for policy in manifest["policies"]
        for seed in manifest["seeds"]
    ]
    return {"manifest": manifest, "runs": runs}


def load_manifest(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text())


def write_results(results: dict[str, Any], path: str | Path) -> None:
    Path(path).write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
