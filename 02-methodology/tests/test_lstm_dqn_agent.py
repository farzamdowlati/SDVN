import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "agents"))
sys.path.insert(0, str(ROOT / "sim"))

from lstm_dqn import LSTMDQNAgent, LSTMDQNConfig
from sdvn_env import Config, SDVNEnv


class LSTMDQNAgentTests(unittest.TestCase):
    def setUp(self):
        self.env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=10, seed=1))
        self.env.reset()
        self.obs = self.env._obs()
        self.next_obs = self.env._obs()
        self.agent = LSTMDQNAgent(self.obs, self.env.action_dim(), LSTMDQNConfig(hidden=16, batch_size=4))

    def test_forecast_shape_matches_controller_count(self):
        forecast = self.agent.forecast(self.obs["window"])
        self.assertEqual(tuple(forecast.shape), (self.env.cfg.K,))
        self.assertTrue(np.isfinite(forecast.numpy()).all())

    def test_pipeline_state_contains_observation_and_forecast(self):
        state = self.agent.state(self.obs)
        self.assertEqual(state.shape[0], self.obs["flat"].shape[0] + self.env.cfg.K)

    def test_forecaster_update_changes_parameters_and_is_finite(self):
        before = [p.detach().clone() for p in self.agent.forecaster.parameters()]
        next_obs, _, _, _ = self.env.step(0)
        loss = self.agent.update_forecaster(self.obs["window"], next_obs["window"])
        after = list(self.agent.forecaster.parameters())
        self.assertTrue(np.isfinite(loss))
        self.assertTrue(any(not bool((a == b).all()) for a, b in zip(before, after)))

    def test_forecaster_target_is_normalized_by_declared_scale(self):
        agent = LSTMDQNAgent(
            self.obs, self.env.action_dim(),
            LSTMDQNConfig(hidden=16, batch_size=4, forecast_scale=10.0),
        )
        raw = np.asarray(self.next_obs["window"], dtype=np.float32)[-1, :, 0:2].sum(axis=1)
        np.testing.assert_allclose(agent._forecast_target(self.next_obs["window"]), raw / 10.0)

    def test_checkpoint_round_trip_preserves_forecast_and_q_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(pathlib.Path(directory) / "lstm_dqn.pt")
            self.agent.save(path)
            loaded = LSTMDQNAgent.load(path, self.obs, self.env.action_dim())
            np.testing.assert_allclose(
                self.agent.forecast(self.obs["window"]).numpy(),
                loaded.forecast(self.obs["window"]).numpy(),
            )
            np.testing.assert_allclose(
                self.agent.state(self.obs),
                loaded.state(self.obs),
            )

    def test_untrained_forecast_equals_persistence(self):
        agent = LSTMDQNAgent(
            self.obs, self.env.action_dim(),
            LSTMDQNConfig(hidden=16, batch_size=4, forecast_scale=10.0),
        )
        window = np.asarray(self.obs["window"], dtype=np.float32)
        expected = window[-1, :, 0:2].sum(axis=1) / 10.0
        np.testing.assert_allclose(agent.forecast(window).numpy(), expected, rtol=1e-5)

    def test_greedy_pipeline_action_respects_mask(self):
        mask = self.obs["action_mask"].copy()
        mask[1:] = False
        state = self.agent.state(self.obs)
        self.assertEqual(self.agent.select_action(state, mask, explore=False), 0)


if __name__ == "__main__":
    unittest.main()
