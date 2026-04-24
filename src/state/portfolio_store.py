from __future__ import annotations

import json
from pathlib import Path


class PortfolioStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            self._data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self._data = {"balances": {}}

    def update_balance(self, symbol: str, amount: float):
        self._data["balances"][symbol] = amount

    def get_balances(self) -> dict:
        return dict(self._data["balances"])

    def save(self):
        self.path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
