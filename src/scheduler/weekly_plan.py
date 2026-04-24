from __future__ import annotations

import random
from datetime import datetime, timezone



def _parse_iso(stamp: str | None) -> datetime | None:
    if not stamp:
        return None
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None


class ActionSelector:
    def __init__(self, strategy_name: str, strategy_cfg: dict):
        self.strategy_name = strategy_name
        self.strategy_cfg = strategy_cfg

    def pick_actions(self, checkpoints, now: datetime | None = None) -> list[str]:
        now = now or datetime.now(timezone.utc)

        aps = self.strategy_cfg.get("actions_per_session", {})
        min_actions = int(aps.get("min", 2))
        max_actions = int(aps.get("max", 4))
        count = random.randint(min_actions, max_actions)

        cooldown = int(self.strategy_cfg.get("cooldown_seconds", 0))
        last_runs = checkpoints.get("action_last_run", {})

        def action_allowed(name: str) -> bool:
            if cooldown <= 0:
                return True
            last = _parse_iso(last_runs.get(name))
            if not last:
                return True
            return (now - last).total_seconds() >= cooldown

        picked: list[str] = []

        required = list(self.strategy_cfg.get("required_actions", []))
        random.shuffle(required)
        for action in required:
            if len(picked) >= count:
                break
            if action_allowed(action):
                picked.append(action)

        weighted = self.strategy_cfg.get("action_weights", {})
        weighted_pool: list[str] = []
        for action, weight in weighted.items():
            if action in picked:
                continue
            if not action_allowed(action):
                continue
            weighted_pool.extend([action] * int(weight))

        while len(picked) < count and weighted_pool:
            candidate = random.choice(weighted_pool)
            if candidate not in picked:
                picked.append(candidate)
            weighted_pool = [name for name in weighted_pool if name != candidate]

        return picked



def update_action_last_run(checkpoints, actions: list[str], timestamp: str):
    state = dict(checkpoints.get("action_last_run", {}))
    for action in actions:
        state[action] = timestamp
    checkpoints.set("action_last_run", state)
