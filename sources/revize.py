"""Revize city calendars (City of Folly Beach, City of North Charleston).

The calendar page loads every entry from calendar_data_handler.php as JSON.
Repeating entries carry an iCalendar RRULE, which is expanded here.
"""
from __future__ import annotations

from datetime import timedelta
from urllib.parse import unquote

from dateutil.rrule import rrulestr

import config
from .common import TZ, get, make_event, now_local, to_local

SKIP_CALENDARS = ("meeting", "training", "trash", "garbage", "recycl")


def fetch(src: dict) -> list[dict]:
    base = src["url"].rstrip("/")
    data = get(f"{base}/_assets_/plugins/revizeCalendar/calendar_data_handler.php", params={
        "webspace": src["webspace"], "relative_revize_url": src.get("revize_host", "//cms2.revize.com"),
        "protocol": "https:",
    }).json()
    now = now_local()
    horizon = now + timedelta(days=config.DAYS_AHEAD)
    out = []
    for e in data:
        cal = (e.get("primary_calendar_name") or "").lower()
        if any(k in cal for k in SKIP_CALENDARS):
            continue
        start, end = to_local(e.get("start")), to_local(e.get("end"))
        if start is None:
            continue
        length = (end - start) if end and end > start else None
        starts = [start]
        if e.get("rrule"):
            try:
                rule = rrulestr(e["rrule"], dtstart=start.replace(tzinfo=None), forceset=True)
                starts = [d.replace(tzinfo=TZ) for d in
                          rule.between(now.replace(tzinfo=None) - timedelta(days=1),
                                       horizon.replace(tzinfo=None), inc=True)]
            except (ValueError, TypeError):
                pass
        desc = unquote(e.get("desc") or "")
        for s in starts:
            out.append(make_event(
                title=e.get("title"), start=s, end=(s + length) if length else None,
                url=e.get("url") or f"{base}/calendar.php",
                venue=e.get("location", ""), description=desc, source=src["name"],
            ))
    return out
