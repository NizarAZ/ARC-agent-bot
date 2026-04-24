from __future__ import annotations


class NonceManager:
    def __init__(self, start_nonce: int = 0):
        self._nonce = start_nonce

    def next(self) -> int:
        value = self._nonce
        self._nonce += 1
        return value
