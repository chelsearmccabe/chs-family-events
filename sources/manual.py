"""Hand-added events from a CSV file — for things no website lists cleanly
(flyers, Facebook posts, neighborhood events, your favorite happy hours).
Edit data/manual_events.csv right on GitHub.

Columns: title, start, end, venue, address, price, url, description, source,
repeat, until

  repeat (optional): daily, weekdays, weekends, or weekly (same weekday as start)
  until  (optional): last date it repeats, e.g. 2027-03-31

A repeating row only needs its first date and times, e.g. a happy hour:
  Oyster Happy Hour,2026-12-07 16:00,2026-12-07 18:00,Bowens Island,,$1 oysters,,,,weekdays,
"""
from __future__ import annotations

import csv
from datetime import timedelta
from pathlib import Path

import config
from .common import make_event, now_local, to_local

REPEAT_DAYS = {"daily": range(7), "weekdays": range(5), "weekends": (5, 6)}


def _occurrences(row):
    """Yield (start, end) for a row, expanding 'repeat' within the next DAYS_AHEAD days."""
    start, end = to_local(row["start"]), to_local(row.get("end") or None)
    repeat = (row.get("repeat") or "").strip().lower()
    if not repeat or start is None:
        yield start, end
        return
    length = (end - start) if end and end > start else None
    until = to_local(row.get("until") or None)
    today = now_local().replace(hour=0, minute=0, second=0, microsecond=0)
    horizon = today + timedelta(days=config.DAYS_AHEAD)
    days = REPEAT_DAYS.get(repeat, (start.weekday(),))   # anything else = weekly
    day = max(start, start.replace(year=today.year, month=today.month, day=today.day))
    while day <= horizon and (until is None or day.date() <= until.date()):
        if day.weekday() in days and day >= start:
            yield day, (day + length) if length else None
        day += timedelta(days=1)


def fetch(src: dict) -> list[dict]:
    path = Path(src.get("path", "data/manual_events.csv"))
    if not path.exists():
        return []
    out = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not (row.get("title") and row.get("start")):
                continue
            for start, end in _occurrences(row):
                out.append(make_event(
                    title=row["title"], start=start, end=end,
                    url=row.get("url", ""), venue=row.get("venue", ""),
                    address=row.get("address", ""), description=row.get("description", ""),
                    price_text=row.get("price", ""), source=row.get("source") or src["name"],
                ))
    return out
