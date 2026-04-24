from __future__ import annotations

from src.tasks.common import execute_action



def run(ctx: dict) -> dict:
    return execute_action("interact_contract", ctx)

