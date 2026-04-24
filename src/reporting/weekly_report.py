from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path



def _parse_stamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None



def build_summary(sessions_dir: Path, since_days: int = 7) -> dict:
    sessions_dir.mkdir(parents=True, exist_ok=True)

    cutoff = datetime.now(timezone.utc) - timedelta(days=since_days)
    action_counts: Counter[str] = Counter()
    profile_counts: Counter[str] = Counter()
    strategy_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()

    considered = 0
    files = sorted(sessions_dir.glob("session-*.json"))
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        stamp = _parse_stamp(payload.get("timestamp"))
        if stamp and stamp < cutoff:
            continue

        considered += 1
        profile = payload.get("profile", "unknown")
        strategy = payload.get("strategy", "unknown")
        profile_counts[profile] += 1
        strategy_counts[strategy] += 1

        for action in payload.get("actions", []):
            action_counts[action.get("action", "unknown")] += 1
            status_counts[action.get("status", "unknown")] += 1

    return {
        "session_count": considered,
        "action_counts": dict(action_counts),
        "profile_counts": dict(profile_counts),
        "strategy_counts": dict(strategy_counts),
        "status_counts": dict(status_counts),
    }



def build_weekly_summary(sessions_dir: Path) -> dict:
    return build_summary(sessions_dir, since_days=7)
