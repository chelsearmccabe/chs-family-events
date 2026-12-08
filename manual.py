"""Hand-added events from a CSV file — for things no website lists cleanly
(flyers, Facebook posts, neighborhood events). Edit data/manual_events.csv
right on GitHub; columns are explained in the file's header row."""
from __future__ import annotations

import csv
from pathlib import Path

from .common import make_event


def fetch(src: dict) -> list[dict]:
    path = Path(src.get("path", "data/manual_events.csv"))
    if not path.exists():
        return []
    out = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not (row.get("title") and row.get("start")):
                continue
            out.append(make_event(
                title=row["title"], start=row["start"], end=row.get("end") or None,
                url=row.get("url", ""), venue=row.get("venue", ""),
                address=row.get("address", ""), description=row.get("description", ""),
                price_text=row.get("price", ""), source=row.get("source") or src["name"],
            ))
    return out
