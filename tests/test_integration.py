import os
import unittest
from unittest.mock import patch

from src.main import main


class TestIntegration(unittest.TestCase):
    @patch.dict(
        os.environ,
        {
            "MAIN_WALLET_ADDRESS": "0x1111111111111111111111111111111111111111",
            "MAIN_PRIVATE_KEY": "0xabc",
            "SECONDARY_WALLET_ADDRESS": "0x2222222222222222222222222222222222222222",
            "SECONDARY_PRIVATE_KEY": "0xdef",
        },
        clear=False,
    )
    def test_run_dry_mode(self):
        code = main(["run", "--dry-run", "--strategy", "balanced"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
