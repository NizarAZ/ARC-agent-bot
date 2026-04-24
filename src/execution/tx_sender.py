from __future__ import annotations

import hashlib
import json
import time


def send_tx(tx: dict, dry_run: bool = False) -> dict:
    if dry_run:
        return {"ok": True, "tx_hash": None, "status": "dry_run"}

    seed = f"{time.time()}::{json.dumps(tx, sort_keys=True)}"
    tx_hash = "0x" + hashlib.sha1(seed.encode("utf-8")).hexdigest()
    return {"ok": True, "tx_hash": tx_hash, "status": "submitted"}
