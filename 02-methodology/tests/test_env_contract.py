import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "sim"))
from sdvn_env import Config, SDVNEnv


class EnvironmentContractTests(unittest.TestCase):
    def test_action_slots_keep_seven_logits_and_mask_cooldown(self):
        env = SDVNEnv(Config(R=9, K=3, vehicles=30, ticks=4, s_cand=3, seed=7))
        obs = env.reset()

        self.assertEqual(env.action_dim(), 1 + env.cfg.s_cand * (env.cfg.K - 1))
        self.assertEqual(len(obs["action_map"]), 7)
        self.assertTrue(obs["action_mask"][0])
        self.assertTrue(all(item is not None for item in obs["action_map"][1:]))

        action = next(i for i, item in enumerate(obs["action_map"]) if item is not None)
        switch, target = obs["action_map"][action]
        env.since_mig[switch] = 0
        refreshed = env._obs()
        self.assertEqual(refreshed["action_map"][action], (switch, target))
        self.assertFalse(refreshed["action_mask"][action])

    def test_action_table_uses_most_loaded_controller_candidates(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=4, s_cand=2, seed=7))
        env.reset()
        env.queue[:] = [1.0, 10.0, 2.0]
        env.last_ctrl[:] = [0, 0, 1, 1, 2, 2]
        env.zone_veh[:] = [1, 1, 8, 7, 1, 1]

        table = env._action_table()
        migrations = [item for item in table[1:] if item is not None]

        self.assertTrue(migrations)
        self.assertTrue(all(switch in (2, 3) for switch, _ in migrations))

    def test_service_rate_observation_is_configured_service_rate(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, mu_override=17.0, seed=2))

        features = env._features()

        self.assertTrue(np.all(features[:, 2] == 17.0))

    def test_flat_norm_is_finite_and_bounded_for_agent_inputs(self):
        env = SDVNEnv(Config(R=15, K=3, vehicles=150, ticks=2, mu_override=45.0, seed=2))
        obs = env.reset()

        self.assertEqual(obs["flat_norm"].shape, obs["flat"].shape)
        self.assertTrue(np.isfinite(obs["flat_norm"]).all())
        self.assertLess(np.max(np.abs(obs["flat_norm"])), 5.0)

    def test_migration_blackout_reduces_target_service_and_is_counted(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=4,
                             migration_blackout=2, seed=11))
        obs = env.reset()
        action = next(
            i for i, migration in enumerate(obs["action_map"])
            if migration is not None and obs["action_mask"][i]
        )

        env.step(action)

        self.assertGreater(env.blackout_ticks, 0)
        self.assertTrue((env.blackout_remaining >= 0).all())

    def test_lead_time_records_prior_migration_before_overload_onset(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=4,
                             overload_tau=1, lead_time_horizon=10, seed=12))
        env.reset()
        env.t = 7
        env.last_migration_tick = 5
        env.queue[:] = env.cfg.capacity + 1

        env._record_overload()

        self.assertEqual(env.lead_time_values, [2] * env.cfg.K)

    def test_handover_induced_migration_is_counted(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=4,
                             handover_induce_window=1, seed=13))
        obs = env.reset()
        action = next(
            i for i, migration in enumerate(obs["action_map"])
            if migration is not None and obs["action_mask"][i]
        )
        switch, target = obs["action_map"][action]
        env.t = 5
        env.last_handover_tick = 4

        env._apply_migration(switch, target)

        self.assertEqual(env.handover_induced_migrations, 1)

    def test_handover_storm_metric_activates_at_threshold(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=2,
                             handover_storm_threshold=0.0, seed=14))
        env.reset()
        env.step(0)

        self.assertGreater(env.handover_storm_ticks, 0)
        self.assertTrue(np.isfinite(env.metrics()["handover_storm_imbalance_mean"]))

    def test_migration_age_observation_is_bounded(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, seed=2))
        features = env._features()
        self.assertTrue(np.all(features[:, 6] <= env.cfg.since_mig_clip))

    def test_step_rejects_invalid_stable_action_without_migration(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, seed=3))
        env.last_ctrl[0] = 0
        env.since_mig[0] = env.cfg.cooldown
        invalid = env.action_dim() - 1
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

    def test_moving_hotspot_shifts_weights_with_time(self):
        env = SDVNEnv(Config(R=15, K=3, vehicles=30, moving_hotspot=True,
                             hotspot_move_every=2, seed=9))
        w0 = env._hotspot_weights(0)
        w2 = env._hotspot_weights(2)
        self.assertFalse(np.array_equal(w0, w2))
        env.t = 2
        env._update_hotspot()
        self.assertTrue(np.array_equal(env.rsu_weight, w2))

    def test_platoon_correlation_shares_speed_within_group(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=10, platoon_size=5,
                             platoon_corr=1.0, seed=10))
        self.assertTrue(np.allclose(env.veh_speed[:5], env.veh_speed[:5][0]))
        self.assertTrue(np.allclose(env.veh_speed[5:], env.veh_speed[5:][0]))

    def test_time_features_are_bounded_and_increase_obs_dim(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, time_features=True,
                             phase_period=20, seed=11))
        obs = env.reset()
        self.assertEqual(obs["time_features"].shape, (2,))
        self.assertEqual(obs["flat"].shape[0], env.obs_dim())
        self.assertLessEqual(np.max(np.abs(obs["time_features"])), 1.0)
        self.assertTrue(np.isfinite(obs["flat_norm"]).all())

    def test_millisecond_blackout_counts_exposure(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=4,
                             migration_blackout_ms=100.0, seed=12))
        obs = env.reset()
        action = next(
            i for i, migration in enumerate(obs["action_map"])
            if migration is not None and obs["action_mask"][i]
        )
        env.step(action)
        self.assertGreater(env.blackout_exposure_ms, 0.0)
        self.assertIn("blackout_exposure_ms", env.metrics())

    def test_millisecond_blackout_actually_reduces_service(self):
        env_a = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2,
                               migration_blackout_ms=1000.0, seed=3))
        env_a.reset()
        env_a.request_queues[0].extend([0] * 50)
        env_a.blackout_ms_remaining[0] = 1000.0
        env_a._serve_and_queue(np.zeros(3))
        env_b = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, seed=3))
        env_b.reset()
        env_b.request_queues[0].extend([0] * 50)
        env_b._serve_and_queue(np.zeros(3))
        self.assertLess(env_a.served_total, env_b.served_total)

    def test_handover_burst_uses_dynamic_controller_ownership(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=1, ticks=2, seed=21))
        env.reset()
        env.veh_pos[0] = 255.0
        env.veh_speed[0] = 10.0
        env.assoc[0] = 0
        env.last_ctrl[1] = 2          # RSU 1 migrated to controller 2
        env._mobility()
        self.assertEqual(env.handover_in[2], 1.0)
        self.assertEqual(env.handover_in[0], 0.0)

    def test_reset_reseed_flag_changes_training_episodes(self):
        env = SDVNEnv(Config(R=3, K=3, vehicles=30, ticks=2, seed=22))
        env.reset()
        a = env.veh_pos.copy()
        env.reset()
        b = env.veh_pos.copy()
        self.assertTrue(np.array_equal(a, b))            # deterministic eval reset
        env.step(0)
        env.reset(reseed=False)
        c = env.veh_pos.copy()
        self.assertFalse(np.array_equal(a, c))           # training stream advances

    def test_migration_cost_injects_control_plane_load(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=2, seed=23))
        obs = env.reset()
        action = next(i for i, m in enumerate(obs["action_map"])
                      if i > 0 and m is not None and obs["action_mask"][i])
        s, j = obs["action_map"][action]
        env._apply_migration(s, j)
        self.assertGreater(env.pending_migration_load[j], 0.0)

    def test_stateful_candidate_table_decoded_from_observation(self):
        env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=2, seed=24))
        obs = env.reset()
        self.assertIsNotNone(env._obs_action_table)
        self.assertEqual(env._obs_action_table, obs["action_map"])


if __name__ == "__main__":
    unittest.main()
