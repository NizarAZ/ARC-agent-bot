from __future__ import annotations

from pathlib import Path

from src.config_loader import ConfigPaths, config_health



def run_preflight(paths: ConfigPaths, bundle: dict) -> dict:
    missing = [
        str(p)
        for p in [paths.networks, paths.profiles, paths.strategies, paths.actions, paths.risk]
        if not Path(p).exists()
    ]
    if missing:
        return {"ok": False, "reason": "missing_files", "errors": missing}

    health = config_health(bundle)
    if not health["ok"]:
        return {"ok": False, "reason": "invalid_config", "errors": health["errors"]}

    risk = bundle.get("risk", {}).get("risk_limits", {})
    max_actions = risk.get("max_actions_per_session", 0)
    if not isinstance(max_actions, int) or max_actions <= 0:
        return {
            "ok": False,
            "reason": "invalid_risk_limits",
            "errors": ["risk_limits.max_actions_per_session must be positive integer"],
        }

    return {"ok": True, "reason": "ok", "errors": []}
