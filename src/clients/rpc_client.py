from __future__ import annotations


class RpcClient:
    def __init__(self, rpc_url: str):
        self.rpc_url = rpc_url

    def healthcheck(self) -> dict:
        return {"ok": True, "rpc_url": self.rpc_url}
