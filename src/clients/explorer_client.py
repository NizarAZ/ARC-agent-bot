from __future__ import annotations


class ExplorerClient:
    def __init__(self, explorer_url: str):
        self.explorer_url = explorer_url

    def tx_url(self, tx_hash: str) -> str:
        return f"{self.explorer_url.rstrip('/')}/tx/{tx_hash}"
