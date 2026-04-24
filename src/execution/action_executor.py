from __future__ import annotations

from datetime import datetime, timezone

from src.clients.faucet_client import FaucetClient
from src.execution.abi_registry import get_abi
from src.execution.action_resolver import resolve_faucet_payload, resolve_pre_txs, resolve_tx_spec
from src.execution.evm_executor import EvmExecutor


class ActionExecutor:
    def __init__(self, actions_cfg: dict, network: dict, dry_run: bool = False):
        self.actions_cfg = actions_cfg.get("actions", {})
        self.network = network
        self.dry_run = dry_run
        self.tx_executor = EvmExecutor(network=network, dry_run=dry_run)

    def execute(self, action_name: str, profile: dict, strategy_name: str, strategy_cfg: dict) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        spec = self.actions_cfg.get(action_name)
        network_name = self.network.get("name")

        if not spec:
            return {
                "action": action_name,
                "timestamp": now,
                "ok": False,
                "status": "error",
                "error_code": "missing_action_spec",
                "tx_hash": None,
                "tx": {},
                "profile": profile.get("name"),
                "strategy": strategy_name,
                "network": network_name,
            }

        ctx = {
            "profile": profile,
            "strategy": strategy_cfg,
            "network": self.network,
        }

        kind = spec.get("kind")
        if kind == "faucet":
            payload = resolve_faucet_payload(spec, ctx)
            faucet = FaucetClient(spec.get("faucet_url"))
            faucet_result = faucet.claim(payload=payload, dry_run=self.dry_run)
            return {
                "action": action_name,
                "timestamp": now,
                "ok": faucet_result.get("ok", False),
                "status": faucet_result.get("status", "error"),
                "error_code": faucet_result.get("error_code"),
                "tx_hash": None,
                "tx": {},
                "profile": profile.get("name"),
                "strategy": strategy_name,
                "network": network_name,
                "response": faucet_result.get("response"),
            }

        tx_spec = resolve_tx_spec(spec, ctx)
        abi = get_abi(spec)

        pre_tx_specs = resolve_pre_txs(spec, ctx)
        pre_tx_results = []
        for idx, pre_spec in enumerate(pre_tx_specs):
            pre_abi = get_abi(pre_spec)
            pre_result = self.tx_executor.execute_tx(
                action_name=f"{action_name}.pre_{idx}",
                tx_spec=pre_spec["tx_spec"],
                abi=pre_abi,
                profile=profile,
            )
            pre_tx_results.append(pre_result)
            if not pre_result.get("ok"):
                return {
                    "action": action_name,
                    "timestamp": now,
                    "ok": False,
                    "status": "error",
                    "error_code": "pre_tx_failed",
                    "tx_hash": pre_result.get("tx_hash"),
                    "tx": pre_result.get("tx", {}),
                    "profile": profile.get("name"),
                    "strategy": strategy_name,
                    "network": network_name,
                    "pre_txs": pre_tx_results,
                }

        tx_result = self.tx_executor.execute_tx(action_name, tx_spec, abi, profile)
        tx_result["strategy"] = strategy_name
        tx_result["network"] = network_name
        if pre_tx_results:
            tx_result["pre_txs"] = pre_tx_results
        return tx_result
