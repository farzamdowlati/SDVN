import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "agents"))
sys.path.insert(0, str(ROOT / "sim"))

from recurrent_dqn import RecurrentDQNAgent, RecurrentDQNConfig, sequence_vector
from sdvn_env import Config, SDVNEnv


class RecurrentDQNAgentTests(unittest.TestCase):
    def setUp(self):
        self.env = SDVNEnv(Config(R=6, K=3, vehicles=30, ticks=10, seed=1))
        self.env.reset()
        self.obs = self.env._obs()
        self.sequence = sequence_vector(self.obs)
        self.agent = RecurrentDQNAgent(
            self.sequence.shape[1], self.env.action_dim(),
            RecurrentDQNConfig(hidden=16, batch_size=4, buffer_size=64, seed=3),
        )

    def test_sequence_shape_and_q_output(self):
        self.assertEqual(self.sequence.ndim, 2)
        self.assertEqual(self.sequence.shape[0], self.obs["window"].shape[0])
        self.assertEqual(self.sequence.shape[1],
                         self.obs["window"].shape[1] * self.obs["window"].shape[2]
                         + self.obs["window"].shape[1])
        q = self.agent.q_values(self.sequence)
        self.assertEqual(tuple(q.shape), (self.env.action_dim(),))

    def test_greedy_action_respects_mask(self):
        mask = self.obs["action_mask"].copy()
        mask[1:] = False
        self.assertEqual(self.agent.select_action(self.sequence, mask, explore=False), 0)

    def test_training_step_updates_parameters_and_is_finite(self):
        before = [p.detach().clone() for p in self.agent.online.parameters()]
        next_obs, reward, done, _ = self.env.step(0)
        next_sequence = sequence_vector(next_obs)
        self.agent.remember(self.sequence, 0, reward, next_sequence, float(done),
                            next_obs["action_mask"])
        # warm replay buffer to batch size
        for _ in range(3):
            self.agent.remember(self.sequence, 0, reward, next_sequence, float(done),
                                next_obs["action_mask"])
        loss = self.agent.train_step()
        after = list(self.agent.online.parameters())
        self.assertIsNotNone(loss)
        self.assertTrue(np.isfinite(loss))
        self.assertTrue(any(not bool((a == b).all()) for a, b in zip(before, after)))

    def test_checkpoint_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(pathlib.Path(directory) / "drqn.pt")
            self.agent.save(path)
            loaded = RecurrentDQNAgent.load(path)
            np.testing.assert_allclose(
                self.agent.q_values(self.sequence).numpy(),
                loaded.q_values(self.sequence).numpy(),
            )


if __name__ == "__main__":
    unittest.main()
