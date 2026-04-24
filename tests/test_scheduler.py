import unittest

from src.scheduler.weekly_plan import ActionSelector


class DummyCheckpoints:
    def __init__(self):
        self.data = {}

    def get(self, key, default=None):
        return self.data.get(key, default)


class TestScheduler(unittest.TestCase):
    def test_action_selector_bounds(self):
        strategy_cfg = {
            "actions_per_session": {"min": 2, "max": 3},
            "required_actions": ["swap_stables"],
            "action_weights": {"swap_stables": 2, "bridge_in": 1, "wallet_transfer": 1},
            "cooldown_seconds": 0,
        }
        selector = ActionSelector("balanced", strategy_cfg)
        actions = selector.pick_actions(DummyCheckpoints())
        self.assertGreaterEqual(len(actions), 2)
        self.assertLessEqual(len(actions), 3)


if __name__ == "__main__":
    unittest.main()
