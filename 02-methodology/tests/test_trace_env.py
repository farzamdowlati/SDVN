import json
import pathlib
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "sim"))
from trace_env import TraceSDVNEnv


class TraceEnvTests(unittest.TestCase):
    def _make(self):
        d = {
            "rsu_ids": ["r0", "r1", "r2"],
            "rsu_x": [0.0, 1.0, 2.0],
            "rsu_y": [0.0, 0.0, 0.0],
            "rsu_ctrl": [0, 1, 2],
            "ticks": [1, 2],
            "counts": [[1, 1, 1], [1, 1, 1]],
            "handover_by_rsu": [[0, 0, 1], [0, 0, 0]],
            "handover_in": [[0, 0, 1], [0, 0, 0]],
            "n_ticks": 2,
            "n_rsus": 3,
            "n_controllers": 3,
        }
        td = tempfile.TemporaryDirectory()
        p = pathlib.Path(td.name) / "loads.json"
        p.write_text(json.dumps(d))
        return td, p

    def test_trace_handover_follows_last_controller(self):
        td, p = self._make()
        try:
            env = TraceSDVNEnv(p)
            env.reset()
            env.last_ctrl[2] = 1       # RSU 2 migrated to controller 1
            env.t = 0
            env._mobility()
            self.assertEqual(env.handover_in[1], 1.0)
            self.assertEqual(env.handover_in[2], 0.0)
            env._demand()
            self.assertGreater(env.handover_rate.sum(), 0.0)
        finally:
            td.cleanup()

    def test_trace_reset_does_not_duplicate_observation(self):
        td, p = self._make()
        try:
            env = TraceSDVNEnv(p)
            env.reset()
            self.assertEqual(len(env.history), 1)
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main()
