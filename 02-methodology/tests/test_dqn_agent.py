import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "agents"))
sys.path.insert(0, str(ROOT / "sim"))

from dqn import DQNAgent, DQNConfig
from sdvn_env import Config, SDVNEnv


class DQNAgentTests(unittest.TestCase):
    def setUp(self):
        self.env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=10, seed=1))
        self.env.reset()
        self.obs = self.env._obs()
        self.agent = DQNAgent(
            self.obs["flat"].shape[0],
            self.env.action_dim(),
            DQNConfig(hidden=16, batch_size=4, buffer_size=64),
        )

    def test_network_outputs_one_q_per_action(self):
        q = self.agent.q_values(self.obs["flat"])
        self.assertEqual(tuple(q.shape), (self.env.action_dim(),))
        self.assertEqual(q.numpy().ndim, 1)

    def test_greedy_action_respects_action_mask(self):
        mask = self.obs["action_mask"].copy()
        mask[1:] = False
        action = self.agent.select_action(self.obs["flat"], mask, explore=False)
        self.assertEqual(action, 0)

    def test_training_step_is_finite_and_updates_parameters(self):
        before = [p.detach().clone() for p in self.agent.online.parameters()]
        for _ in range(8):
            action = self.agent.select_action(
                self.obs["flat"], self.obs["action_mask"], explore=False
            )
            next_obs, reward, done, _ = self.env.step(action)
            self.agent.remember(
                self.obs["flat"],
                action,
                reward,
                next_obs["flat"],
                float(done),
                next_obs["action_mask"],
            )
            loss = self.agent.train_step()
            self.obs = next_obs
            if done:
                break
        after = list(self.agent.online.parameters())
        self.assertTrue(all(torch_equal(a, b) for a, b in zip(before, after)) is False)
        if loss is not None:
            self.assertTrue(np.isfinite(loss))

    def test_same_seed_initializes_identical_q_values(self):
        first = DQNAgent(
            self.obs["flat"].shape[0], self.env.action_dim(), DQNConfig(hidden=16, seed=5)
        )
        second = DQNAgent(
            self.obs["flat"].shape[0], self.env.action_dim(), DQNConfig(hidden=16, seed=5)
        )
        np.testing.assert_allclose(
            first.q_values(self.obs["flat"]).numpy(),
            second.q_values(self.obs["flat"]).numpy(),
        )

    def test_checkpoint_round_trip_preserves_q_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(pathlib.Path(directory) / "dqn.pt")
            self.agent.save(path)
            loaded = DQNAgent.load(path)
            np.testing.assert_allclose(
                self.agent.q_values(self.obs["flat"]).numpy(),
                loaded.q_values(self.obs["flat"]).numpy(),
            )


def torch_equal(a, b):
    return bool((a == b).all())


if __name__ == "__main__":
    unittest.main()
