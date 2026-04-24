import unittest

from src.main import parse_args


class TestCli(unittest.TestCase):
    def test_legacy_flags_map_to_run(self):
        args = parse_args([
            "--dry-run",
            "--strategy",
            "config/strategy.yaml",
            "--risk",
            "config/risk_limits.yaml",
        ])
        self.assertEqual(args.command, "run")
        self.assertTrue(args.dry_run)
        self.assertEqual(args.strategies_config, "config/strategy.yaml")

    def test_run_subcommand_strategy(self):
        args = parse_args(["run", "--strategy", "balanced", "--dry-run"])
        self.assertEqual(args.command, "run")
        self.assertEqual(args.strategy, "balanced")
        self.assertTrue(args.dry_run)

    def test_strategies_show(self):
        args = parse_args(["strategies", "show", "--name", "balanced"])
        self.assertEqual(args.command, "strategies")
        self.assertEqual(args.operation, "show")
        self.assertEqual(args.name, "balanced")


if __name__ == "__main__":
    unittest.main()
