from __future__ import annotations

from datetime import datetime, timezone

from src.scheduler.rotation import select_profile, select_strategy
from src.scheduler.weekly_plan import ActionSelector


class SessionScheduler:
    def __init__(self, config_bundle: dict, checkpoint_store):
        self._cfg = config_bundle
        self._checkpoint_store = checkpoint_store

    def build_session(
        self,
        network_name: str,
        requested_profile: str | None = None,
        requested_strategy: str | None = None,
    ) -> dict:
        profile = select_profile(
            self._cfg["profiles"],
            checkpoints=self._checkpoint_store,
            network_name=network_name,
            requested_profile=requested_profile,
        )

        strategy_name, strategy_cfg = select_strategy(
            self._cfg["strategies"],
            profile=profile,
            checkpoints=self._checkpoint_store,
            requested_strategy=requested_strategy,
        )

        selector = ActionSelector(strategy_name, strategy_cfg)
        actions = selector.pick_actions(self._checkpoint_store)

        now = datetime.now(timezone.utc).isoformat()
        return {
            "timestamp": now,
            "network": network_name,
            "profile": profile,
            "strategy_name": strategy_name,
            "strategy": strategy_cfg,
            "actions": actions,
        }
