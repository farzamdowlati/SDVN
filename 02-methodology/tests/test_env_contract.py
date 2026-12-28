import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "sim"))
from sdvn_env import Config, SDVNEnv


class EnvironmentContractTests(unittest.TestCase):
    def test_action_ids_keep_same_switch_target_semantics_after_state_changes(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=4, s_cand=3, seed=7))
        action = env.migration_to_action(1, 2)

        self.assertEqual(env.action_dim(), 1 + env.cfg.R * env.cfg.K)
        self.assertEqual(env.action_to_migration(action), (1, 2))

        env.last_ctrl[1] = 0
        env.since_mig[1] = env.cfg.cooldown
        self.assertEqual(env.action_to_migration(action), (1, 2))
        self.assertTrue(env.action_mask()[action])

        env.last_ctrl[1] = 2
        self.assertEqual(env.action_to_migration(action), (1, 2))
        self.assertFalse(env.action_mask()[action])

    def test_service_rate_observation_is_configured_service_rate(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, mu_override=17.0, seed=2))

        features = env._features()

        self.assertTrue(np.all(features[:, 2] == 17.0))

    def test_step_rejects_invalid_stable_action_without_migration(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, seed=3))
        env.last_ctrl[0] = 0
        env.since_mig[0] = env.cfg.cooldown
        invalid = env.migration_to_action(0, 0)
        before = env.last_ctrl.copy()

        _, _, _, info = env.step(invalid)

        self.assertTrue(np.array_equal(env.last_ctrl, before))
        self.assertFalse(info["action_valid"])

    def test_reward_sum_matches_rewards_returned_by_steps(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=3, seed=4))
        rewards = []
        obs = env.reset()
        done = False
        while not done:
            obs, reward, done, _ = env.step(0)
            rewards.append(reward)

        self.assertAlmostEqual(env.reward_sum, sum(rewards))
        self.assertNotEqual(env.reward_sum, 0.0)

    def test_handover_total_is_integer_count_not_ewma(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=4, seed=5))
        env.reset()
        for _ in range(4):
            env.step(0)

        self.assertEqual(env.metrics()["handover_total"], env.handover_total)
        self.assertEqual(env.metrics()["handover_total"], round(env.metrics()["handover_total"]))

    def test_overload_event_requires_configured_persistence(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=3, overload_tau=2, seed=6))
        env.reset()
        env.queue[:] = env.cfg.capacity + 1

        env._record_overload()
        self.assertEqual(len(env.overload_onset), 0)

        env._record_overload()
        self.assertEqual(len(env.overload_onset), env.cfg.K)

    def test_response_time_is_measured_from_completed_requests(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, mu_override=10.0, seed=8))
        env.reset()
        env.step(0)
        env.step(0)

        self.assertGreater(len(env.response_times), 0)
        self.assertGreater(np.percentile(env.response_times, 95), 0.0)


if __name__ == "__main__":
    unittest.main()
