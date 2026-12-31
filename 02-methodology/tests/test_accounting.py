#!/usr/bin/env python3
"""Regression: per-request accounting reconciles offered = served + dropped + queued."""
from __future__ import annotations
import sys
import unittest
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from sdvn_env import Config, SDVNEnv  # noqa: E402


class AccountingTest(unittest.TestCase):
    def test_offered_equals_served_dropped_queued(self):
        for seed in (100, 101):
            env = SDVNEnv(Config(ticks=120, vehicles=120, K=3, R=15,
                                 target_util=0.95, seed=seed))
            obs = env.reset()
            done = False
            while not done:
                obs, _, done, _ = env.step(0)
            m = env.metrics()
            self.assertEqual(m["accounting_residual"], 0.0)
            self.assertAlmostEqual(
                m["offered_requests"],
                m["served_requests"] + m["drops"] + m["queue_remaining"],
                places=6,
            )
            self.assertGreater(m["offered_requests"], 0.0)
            self.assertGreaterEqual(m["served_fraction"], 0.0)
            self.assertLessEqual(m["served_fraction"], 1.0)


if __name__ == "__main__":
    unittest.main()
