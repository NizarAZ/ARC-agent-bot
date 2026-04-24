from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Any


class EvmExecutor:
    def __init__(self, network: dict, dry_run: bool = False, timeout: int = 120):
        self.network = network
        self.dry_run = dry_run
        self.timeout = timeout
        self._w3 = None

    def _get_web3(self):
        if self._w3 is not None:
            return self._w3

        from web3 import Web3

        rpc_url = self.network.get("rpc_url")
        self._w3 = Web3(Web3.HTTPProvider(rpc_url))
        return self._w3

    def _private_key(self, profile: dict) -> str:
        env_name = profile.get("private_key_env", "")
        return os.getenv(env_name, "")

    def _normalize_arg(self, value):
        if isinstance(value, list):
            return [self._normalize_arg(v) for v in value]
        if isinstance(value, dict):
            return {k: self._normalize_arg(v) for k, v in value.items()}

        if isinstance(value, str) and re.match(r"^0x[a-fA-F0-9]{40}$", value):
            from web3 import Web3

            return Web3.to_checksum_address(value)
        return value

    def execute_tx(
        self,
        action_name: str,
        tx_spec: dict,
        abi: list[dict[str, Any]],
        profile: dict,
    ) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        profile_name = profile.get("name")
        profile_addr = profile.get("address")

        if self.dry_run:
            return {
                "action": action_name,
                "timestamp": now,
                "ok": True,
                "status": "dry_run",
                "error_code": None,
                "tx_hash": None,
                "tx": {
                    "nonce": None,
                    "gas_used": None,
                    "effective_gas_price": None,
                    "explorer_url": None,
                },
                "profile": profile_name,
                "profile_address": profile_addr,
            }

        private_key = self._private_key(profile)
        if not private_key:
            return {
                "action": action_name,
                "timestamp": now,
                "ok": False,
                "status": "error",
                "error_code": "missing_private_key_env",
                "tx_hash": None,
                "tx": {},
                "profile": profile_name,
                "profile_address": profile_addr,
            }

        try:
            from web3 import Web3

            w3 = self._get_web3()
            if not w3.is_connected():
                raise RuntimeError("rpc_unreachable")

            account = w3.eth.account.from_key(private_key)
            sender = Web3.to_checksum_address(account.address)
            to = Web3.to_checksum_address(tx_spec["to"])

            nonce = w3.eth.get_transaction_count(sender, "pending")
            contract = w3.eth.contract(address=to, abi=abi)
            args = [self._normalize_arg(arg) for arg in tx_spec.get("args", [])]
            fn = getattr(contract.functions, tx_spec["function"])(*args)

            tx_params = {
                "from": sender,
                "nonce": nonce,
                "chainId": int(self.network["chain_id"]),
                "value": int(tx_spec.get("value", 0)),
            }

            gas_price = w3.eth.gas_price
            tx_params["gasPrice"] = gas_price
            try:
                estimated = fn.estimate_gas(tx_params)
                tx_params["gas"] = int(estimated * 1.2)
            except Exception:
                tx_params["gas"] = 500000

            built = fn.build_transaction(tx_params)
            signed = account.sign_transaction(built)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=self.timeout)

            hash_hex = tx_hash.hex()
            explorer_base = self.network.get("explorer_url", "").rstrip("/")
            explorer_url = f"{explorer_base}/tx/{hash_hex}" if explorer_base else None

            return {
                "action": action_name,
                "timestamp": now,
                "ok": bool(receipt and int(receipt.get("status", 0)) == 1),
                "status": "confirmed" if int(receipt.get("status", 0)) == 1 else "reverted",
                "error_code": None if int(receipt.get("status", 0)) == 1 else "tx_reverted",
                "tx_hash": hash_hex,
                "tx": {
                    "nonce": nonce,
                    "gas_used": int(receipt.get("gasUsed", 0)),
                    "effective_gas_price": int(receipt.get("effectiveGasPrice", gas_price)),
                    "explorer_url": explorer_url,
                },
                "profile": profile_name,
                "profile_address": profile_addr,
            }

        except Exception as exc:
            return {
                "action": action_name,
                "timestamp": now,
                "ok": False,
                "status": "error",
                "error_code": f"tx_error:{exc}",
                "tx_hash": None,
                "tx": {},
                "profile": profile_name,
                "profile_address": profile_addr,
            }
