from __future__ import annotations


def build_tx(action: str, params: dict) -> dict:
    return {
        "action": action,
        "params": params,
    }
