import unittest

from src.execution.action_executor import ActionExecutor


class TestActionExecution(unittest.TestCase):
    def setUp(self):
        self.actions_cfg = {
            "actions": {
                "claim_faucet": {
                    "kind": "faucet",
                    "faucet_url": "https://example.test/faucet",
                    "payload": {"wallet": "profile.address"},
                },
                "wallet_transfer": {
                    "kind": "tx",
                    "to": "0x0000000000000000000000000000000000000000",
                    "abi_ref": "erc20",
                    "function": "transfer",
                    "arg_mapping": ["profile.address", "strategy.params.transfer_amount"],
                    "value": "0",
                },
                "provide_liquidity": {
                    "kind": "tx",
                    "to": "0x0ef57CC428c851e9a9b7cD97190EF3D3EFe4B631",
                    "abi_ref": "uniswap_v2_router",
                    "function": "addLiquidity",
                    "pre_txs": [
                        {
                            "to": "0x3600000000000000000000000000000000000000",
                            "abi_ref": "erc20",
                            "function": "approve",
                            "arg_mapping": [
                                "0x0ef57CC428c851e9a9b7cD97190EF3D3EFe4B631",
                                "strategy.params.lp_amount_a",
                            ],
                        }
                    ],
                    "arg_mapping": [
                        "0x3600000000000000000000000000000000000000",
                        "0x89B50855Aa3bE2F677cD6303Cec089B5F319D72a",
                        "strategy.params.lp_amount_a",
                        "strategy.params.lp_amount_b",
                        "strategy.params.lp_amount_a_min",
                        "strategy.params.lp_amount_b_min",
                        "profile.address",
                        "computed.deadline",
                    ],
                    "deadline_seconds": 300,
                },
            }
        }
        self.network = {
            "name": "Arc Testnet",
            "rpc_url": "https://rpc.testnet.arc.network",
            "chain_id": 5042002,
            "explorer_url": "https://testnet.arcscan.app",
        }
        self.profile = {
            "name": "main",
            "address": "0x1111111111111111111111111111111111111111",
            "private_key_env": "MAIN_PRIVATE_KEY",
        }
        self.strategy = {
            "params": {
                "transfer_amount": "1000",
                "lp_amount_a": "1000",
                "lp_amount_b": "1000",
                "lp_amount_a_min": "1",
                "lp_amount_b_min": "1",
            }
        }

    def test_faucet_action_dry_run(self):
        executor = ActionExecutor(self.actions_cfg, self.network, dry_run=True)
        result = executor.execute("claim_faucet", self.profile, "balanced", self.strategy)
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "dry_run")

    def test_tx_action_dry_run(self):
        executor = ActionExecutor(self.actions_cfg, self.network, dry_run=True)
        result = executor.execute("wallet_transfer", self.profile, "balanced", self.strategy)
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "dry_run")

    def test_unknown_action(self):
        executor = ActionExecutor(self.actions_cfg, self.network, dry_run=True)
        result = executor.execute("missing", self.profile, "balanced", self.strategy)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error_code"], "missing_action_spec")

    def test_pre_txs_execute_in_dry_run(self):
        executor = ActionExecutor(self.actions_cfg, self.network, dry_run=True)
        result = executor.execute("provide_liquidity", self.profile, "balanced", self.strategy)
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "dry_run")
        self.assertIn("pre_txs", result)
        self.assertEqual(len(result["pre_txs"]), 1)
        self.assertEqual(result["pre_txs"][0]["status"], "dry_run")


if __name__ == "__main__":
    unittest.main()
