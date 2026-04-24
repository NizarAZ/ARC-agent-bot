import unittest

from src.tasks.bridge_in import run as run_bridge


class FakeExecutor:
    def execute(self, action_name, profile, strategy_name, strategy_cfg):
        return {
            "action": action_name,
            "ok": True,
            "status": "dry_run",
            "error_code": None,
            "profile": profile.get("name"),
            "strategy": strategy_name,
            "network": "Arc Testnet",
            "tx": {},
            "tx_hash": None,
        }


class TestTasks(unittest.TestCase):
    def test_bridge_task_delegates_to_executor(self):
        result = run_bridge(
            {
                "action_executor": FakeExecutor(),
                "profile": {"name": "main"},
                "strategy_name": "balanced",
                "strategy": {"params": {}},
            }
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["action"], "bridge_in")


if __name__ == "__main__":
    unittest.main()
