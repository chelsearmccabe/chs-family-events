"""Venues whose month calendar links an "add to calendar" .ics file per event
(North Charleston Coliseum & Performing Arts Center).

Reads this month's and next month's calendar pages, collects the per-event
iCal links, and reads each one.
"""
from __future__ import annotations

import re
from datetime import timedelta
from urllib.parse import urljoin

from .common import get, now_local
from .ical import parse_ics

MAX_EVENTS = 60


def fetch(src: dict) -> list[dict]:
    base = src["url"].rstrip("/")
    pattern = re.compile(src.get("ical_link_pattern", r"/events/ical/[^\"'\s<>]+"))
    today = now_local()
    links = []
    for month in (today, today.replace(day=1) + timedelta(days=32)):
        page = src["month_url"].format(base=base, year=month.year, month=month.month)
        for link in pattern.findall(get(page).text):
            full = urljoin(base + "/", link)
            if full not in links:
                links.append(full)
    out = []
    for link in links[:MAX_EVENTS]:
        try:
            text = get(link).text
        except Exception:  # noqa: BLE001 — skip one broken event
            continue
        for ev in parse_ics(text, src["name"]):
            ev["address"] = src.get("venue", "")      # the room name alone doesn't say where
            out.append(ev)
    return out
