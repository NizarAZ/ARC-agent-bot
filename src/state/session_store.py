from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class SessionStore:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def write(self, payload: dict) -> Path:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = self.base_dir / f"session-{stamp}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
