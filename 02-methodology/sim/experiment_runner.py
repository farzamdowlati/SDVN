"""Manifest-driven, reproducible Tier-1 experiment runner."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from baselines import BASELINES
from sdvn_env import Config, SDVNEnv


def run_once(
    policy_name: str,
    config: dict[str, Any],
    seed: int,
    scenario: str = "default",
) -> dict[str, Any]:
    """Run one policy/seed cell and return raw metrics plus provenance."""
    if policy_name not in BASELINES:
        raise ValueError(f"unknown policy: {policy_name}")
    values = dict(config)
    values["seed"] = seed
    resolved = Config(**values)
    env = SDVNEnv(resolved)
    values = asdict(resolved)
    obs = env.reset()
    done = False
    while not done:
        action = BASELINES[policy_name](env, obs)
        obs, _, done, _ = env.step(action)
    return {
        "scenario": scenario,
        "policy": policy_name,
        "seed": seed,
        "config": values,
        **env.metrics(),
        "reward_sum": float(env.reward_sum),
    }


def run_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Run every policy/seed cell in a manifest in declared order."""
    required = {"seeds", "policies"}
    missing = required - set(manifest)
    if missing:
        raise ValueError(f"manifest missing keys: {sorted(missing)}")
    if "base_config" not in manifest and "scenarios" not in manifest:
        raise ValueError("manifest requires base_config or scenarios")
    unknown = set(manifest["policies"]) - set(BASELINES)
    if unknown:
        raise ValueError(f"unknown policies: {sorted(unknown)}")
    if "scenarios" in manifest:
        scenarios = [
            (str(item["name"]), dict(item.get("config", {})))
            for item in manifest["scenarios"]
        ]
    else:
        scenarios = [("default", dict(manifest["base_config"]))]
    runs = []
    for scenario, overrides in scenarios:
        config = dict(manifest.get("base_config", {}))
        config.update(overrides)
        for policy in manifest["policies"]:
            for seed in manifest["seeds"]:
                runs.append(run_once(policy, config, int(seed), scenario))
    return {"manifest": manifest, "runs": runs}


def load_manifest(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text())


def write_results(results: dict[str, Any], path: str | Path) -> None:
    Path(path).write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
