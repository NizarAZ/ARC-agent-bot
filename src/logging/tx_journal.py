from __future__ import annotations

import json
from pathlib import Path


class TxJournal:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, tx_result: dict):
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(tx_result) + "\n")
