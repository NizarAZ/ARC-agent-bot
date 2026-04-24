from __future__ import annotations



def execute_action(action: str, ctx: dict) -> dict:
    executor = ctx["action_executor"]
    return executor.execute(
        action_name=action,
        profile=ctx["profile"],
        strategy_name=ctx["strategy_name"],
        strategy_cfg=ctx["strategy"],
    )

