import os
import unittest
from unittest.mock import patch

from src.config_loader import config_health, default_config_paths, load_configs, validate_actions


class TestConfigValidation(unittest.TestCase):
    @patch.dict(
        os.environ,
        {
            "MAIN_WALLET_ADDRESS": "0x1111111111111111111111111111111111111111",
            "SECONDARY_WALLET_ADDRESS": "0x2222222222222222222222222222222222222222",
        },
        clear=False,
    )
    def test_default_config_health(self):
        bundle = load_configs(default_config_paths())
        health = config_health(bundle)
        self.assertTrue(health["ok"], msg=f"Expected healthy config, got {health['errors']}")

    def test_validate_actions_rejects_unknown_kind(self):
        errors = validate_actions({"actions": {"x": {"kind": "weird"}}})
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
