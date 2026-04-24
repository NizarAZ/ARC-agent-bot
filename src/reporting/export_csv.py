from __future__ import annotations

import csv
from pathlib import Path



def _write_counts(counts: dict, out_file: Path, label: str):
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([label, "count"])
        for key, value in sorted(counts.items()):
            writer.writerow([key, value])



def export_action_counts(summary: dict, out_file: Path):
    _write_counts(summary.get("action_counts", {}), out_file, "action")



def export_profile_counts(summary: dict, out_file: Path):
    _write_counts(summary.get("profile_counts", {}), out_file, "profile")



def export_strategy_counts(summary: dict, out_file: Path):
    _write_counts(summary.get("strategy_counts", {}), out_file, "strategy")
