from __future__ import annotations


def within_limits(action_count: int, max_actions: int) -> bool:
    return action_count <= max_actions
