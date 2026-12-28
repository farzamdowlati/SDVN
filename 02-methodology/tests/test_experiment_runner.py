import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "sim"))
from experiment_runner import run_manifest


class ExperimentRunnerTests(unittest.TestCase):
    def test_manifest_run_is_reproducible_and_keeps_per_seed_rows(self):
        manifest = {
            "name": "test-manifest",
            "base_config": {"R": 3, "K": 3, "vehicles": 30, "ticks": 20},
            "seeds": [0, 1],
            "policies": ["B0_static", "B2_threshold"],
        }

        first = run_manifest(manifest)
        second = run_manifest(manifest)

        self.assertEqual(first, second)
        self.assertEqual(len(first["runs"]), 4)
        self.assertEqual(
            {(row["policy"], row["seed"]) for row in first["runs"]},
            {(policy, seed) for policy in manifest["policies"] for seed in manifest["seeds"]},
        )
        self.assertEqual(first["manifest"], manifest)

    def test_manifest_rejects_unknown_policy(self):
        manifest = {
            "name": "bad-manifest",
            "base_config": {"ticks": 2},
            "seeds": [0],
            "policies": ["not-a-policy"],
        }

        with self.assertRaises(ValueError):
            run_manifest(manifest)

    def test_scenario_matrix_keeps_scenario_identity_and_config(self):
        manifest = {
            "name": "matrix-manifest",
            "scenarios": [
                {"name": "balanced", "config": {"ticks": 4, "vehicles": 10}},
                {"name": "hotspot", "config": {"ticks": 4, "vehicles": 10, "hotspot_mult": 5.0}},
            ],
            "seeds": [0],
            "policies": ["B0_static"],
        }

        result = run_manifest(manifest)

        self.assertEqual(len(result["runs"]), 2)
        self.assertEqual([row["scenario"] for row in result["runs"]], ["balanced", "hotspot"])
        self.assertEqual(result["runs"][0]["config"]["hotspot_mult"], 3.0)
        self.assertEqual(result["runs"][1]["config"]["hotspot_mult"], 5.0)

    def test_manifest_requires_base_config_or_scenarios(self):
        manifest = {"name": "invalid", "seeds": [0], "policies": ["B0_static"]}

        with self.assertRaises(ValueError):
            run_manifest(manifest)


if __name__ == "__main__":
    unittest.main()
