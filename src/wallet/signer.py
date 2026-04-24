from __future__ import annotations

import os


class WalletSigner:
    def __init__(self):
        self.private_key = os.getenv("PRIVATE_KEY", "")
        self.address = os.getenv("WALLET_ADDRESS", "")

    def is_configured(self) -> bool:
        return bool(self.private_key and self.address)
