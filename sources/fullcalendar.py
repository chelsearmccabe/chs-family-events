"""Town calendars that feed a FullCalendar widget with JSON
(Town of James Island, City of Isle of Palms — both use the
"vc3-fullcalendar-events-feed" endpoint).

These feeds only give a title, time and link, so most of the sorting
happens on the title. Room bookings and meetings are skipped.
"""
from __future__ import annotations

from datetime import timedelta
from urllib.parse import urljoin

import config
from .common import get, make_event, now_local

SKIP = ("reserved", "private", "hoa", "cancelled", "canceled", "closed", "council",
        "committee", "commission", "bza", "board", "office hours", "meeting")


def fetch(src: dict) -> list[dict]:
    start = now_local().replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=config.DAYS_AHEAD + 1)
    feed = urljoin(src["url"], src.get("feed_path", "/vc3-fullcalendar-events-feed"))
    data = get(feed, params={
        "id": src.get("calendar_id", "events_calendar"), "display": "all_events",
        "start": start.isoformat(), "end": end.isoformat(),
    }).json()
    out = []
    for e in data:
        title = (e.get("title") or "").strip()
        if not title or any(k in title.lower() for k in SKIP):
            continue
        out.append(make_event(
            title=title, start=e.get("start"), end=e.get("end"),
            all_day=e.get("allDay", False), url=urljoin(src["url"], e.get("url") or ""),
            venue=src.get("venue", ""), source=src["name"],
        ))
    return out
