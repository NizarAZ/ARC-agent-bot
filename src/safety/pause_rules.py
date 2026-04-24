from __future__ import annotations

from pathlib import Path

import yaml



def should_pause(risk_path: Path) -> bool:
    if not risk_path.exists():
        return False
    with risk_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    pause_file = cfg.get("risk_limits", {}).get("pause_file", "data/pause.flag")
    return Path(pause_file).exists()
