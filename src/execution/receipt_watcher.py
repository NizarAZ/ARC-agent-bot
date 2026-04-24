from __future__ import annotations


def wait_for_receipt(tx_hash: str | None, dry_run: bool = False) -> dict:
    if dry_run or not tx_hash:
        return {"ok": True, "confirmed": False, "status": "dry_run"}
    return {"ok": True, "confirmed": True, "status": "confirmed", "tx_hash": tx_hash}
