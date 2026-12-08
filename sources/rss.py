"""Event RSS feeds (e.g. Charleston County Parks, CHS Today).

Event feeds put the event date in <pubDate>. Some (CHS Today) also add
"— When: … — Where: … — Admission: …" to the description, which is parsed
for the venue and price.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from .common import TZ, clean, get, make_event, to_local

FIELD = re.compile(r"—\s*(When|Where|Admission|Category):\s*([^—]+)")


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
        # "Through <date>" means a long-running series whose pubDate is its first day.
        if "through" in fields.get("when", "").lower():
            continue
        # Feeds that stamp 23:59:59 only know the day, not the time.
        all_day = start.hour == 23 and start.minute == 59
        if all_day:
            start = start.replace(hour=0, minute=0, second=0)
        cats = [clean(c.text) for c in item.findall("category") if c.text]
        body = FIELD.sub("", desc).strip()
        out.append(make_event(
            title=title, start=start.astimezone(TZ), url=item.findtext("link") or "",
            venue=fields.get("where", ""),
            description=f"{body} {('Categories: ' + ', '.join(cats)) if cats else ''}",
            price_text=fields.get("admission", ""),
            source=src["name"], all_day=all_day,
        ))
    return out
