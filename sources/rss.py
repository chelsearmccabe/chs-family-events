"""Event RSS feeds (e.g. Charleston County Parks, CHS Today).

Event feeds put the event date in <pubDate>. Some (CHS Today) also add
"— When: … — Where: … — Admission: …" to the description, which is parsed
for the venue and price.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime

from .common import TZ, clean, get, make_event, to_local

FIELD = re.compile(r"—\s*(When|Where|Admission|Category):\s*([^—]+)")
THROUGH = re.compile(r"through\s+(?:\w+day,\s*)?([A-Z][a-z]+)\s+(\d{1,2})(?:,\s*(\d{4}))?", re.I)


def _through_date(when: str, series_start: datetime):
    """'Through Friday, October 1 · 4–6 p.m.' → Oct 1 (in the right year), end of day."""
    m = THROUGH.search(when)
    if not m:
        return None
    month, day, year = m.group(1), int(m.group(2)), m.group(3)
    try:
        d = datetime.strptime(f"{month} {day} {year or series_start.year}", "%B %d %Y")
    except ValueError:
        return None
    d = d.replace(hour=23, minute=59, tzinfo=TZ)
    if not year and d < series_start:
        d = d.replace(year=d.year + 1)
    return d


def fetch(src: dict) -> list[dict]:
    root = ET.fromstring(get(src["url"]).content)
    out = []
    for item in root.iter("item"):
        title = item.findtext("title") or ""
        pub = item.findtext("pubDate")
        if not (title and pub):
            continue
        start = to_local(pub)
        if start is None:
            continue
        desc_raw = item.findtext("description") or ""
        desc = clean(desc_raw)
        fields = {k.lower(): v.strip() for k, v in FIELD.findall(desc)}
        # "Through <date>" means a repeating series (happy hours, trivia nights…)
        # whose pubDate is its first day. These go in the page's "Ongoing" list.
        when = fields.get("when", "")
        through = _through_date(when, start) if "through" in when.lower() else None
        if "through" in when.lower() and through is None:
            continue
        # Feeds that stamp 23:59:59 only know the day, not the time.
        all_day = start.hour == 23 and start.minute == 59
        if all_day:
            start = start.replace(hour=0, minute=0, second=0)
        cats = [clean(c.text) for c in item.findall("category") if c.text]
        body = FIELD.sub("", desc).strip()
        body = re.sub(r"^\d{1,2}/\d{1,2}/\d{4}\s+to\s+\d{1,2}/\d{1,2}/\d{4}\s*-\s*", "", body)
        ev = make_event(
            title=title, start=start.astimezone(TZ), end=through,
            url=item.findtext("link") or "", venue=fields.get("where", ""),
            description=f"{body} {('Categories: ' + ', '.join(cats)) if cats else ''}",
            price_text=fields.get("admission", ""),
            source=src["name"], all_day=all_day,
        )
        if through:
            ev["ongoing"] = True
            ev["when_text"] = when.strip()
        out.append(ev)
    return out
