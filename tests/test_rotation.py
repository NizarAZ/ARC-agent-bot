import unittest

from src.scheduler.rotation import select_profile, select_strategy


class DummyCheckpoints:
    def __init__(self):
        self.data = {}

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value


class TestRotation(unittest.TestCase):
    def test_profile_round_robin(self):
        checkpoints = DummyCheckpoints()
        profiles_cfg = {
            "profiles": [
                {"name": "p1", "enabled": True, "networks": ["arc_testnet"]},
                {"name": "p2", "enabled": True, "networks": ["arc_testnet"]},
            ]
        }

        first = select_profile(profiles_cfg, checkpoints, "arc_testnet")
        second = select_profile(profiles_cfg, checkpoints, "arc_testnet")
        self.assertEqual(first["name"], "p1")
        self.assertEqual(second["name"], "p2")

    def test_weighted_strategy_rotation(self):
        checkpoints = DummyCheckpoints()
        profile = {"name": "p1", "strategies": ["a", "b"]}
        strategies_cfg = {
            "strategies": {
                "a": {"weight": 3},
                "b": {"weight": 1},
            }
        }

        picked = []
        for _ in range(4):
            name, _ = select_strategy(strategies_cfg, profile, checkpoints)
            picked.append(name)

        self.assertEqual(picked.count("a"), 3)
        self.assertEqual(picked.count("b"), 1)


if __name__ == "__main__":
    unittest.main()
