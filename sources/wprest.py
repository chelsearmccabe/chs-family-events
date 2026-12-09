"""WordPress sites that keep events as their own post type (Firefly Distillery,
Boone Hall). The dates live in custom fields; this finds them automatically
by looking for fields named like "date"/"start" and "time".
"""
from __future__ import annotations

import re
from datetime import datetime

from .common import TZ, clean, get, make_event

DATE_FORMATS = ("%Y%m%d", "%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S")


def _parse_date(value):
    value = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value[:len(datetime.now().strftime(fmt))], fmt)
        except ValueError:
            continue
    return None


def _parse_time(value):
    m = re.match(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*([ap]\.?m\.?)?", str(value).strip(), re.I)
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if m.group(3) and m.group(3).lower().startswith("p") and h < 12:
        h += 12
    if m.group(3) and m.group(3).lower().startswith("a") and h == 12:
        h = 0
    return h, mi


def _fields(post):
    f = {}
    for bucket in ("acf", "meta"):
        if isinstance(post.get(bucket), dict):
            f.update({k.lower(): v for k, v in post[bucket].items() if isinstance(v, (str, int))})
    return f


def _when(fields):
    date_key = next((k for k in fields if re.search(r"(start.*date|date.*start|^event_?date$|^date$)", k)
                     and _parse_date(fields[k])), None) or \
        next((k for k in fields if "date" in k and "end" not in k and _parse_date(fields[k])), None)
    if not date_key:
        return None, None
    day = _parse_date(fields[date_key])
    start_t = next((_parse_time(v) for k, v in fields.items()
                    if "time" in k and "end" not in k and _parse_time(v)), None)
    end_t = next((_parse_time(v) for k, v in fields.items() if "end" in k and "time" in k and _parse_time(v)), None)
    start = day.replace(hour=start_t[0], minute=start_t[1]) if start_t else day
    end = day.replace(hour=end_t[0], minute=end_t[1]) if end_t else None
    return start.replace(tzinfo=TZ), (end.replace(tzinfo=TZ) if end else None)


def fetch(src: dict) -> list[dict]:
    base = src["url"].rstrip("/")
    out = []
    for post_type in src.get("post_types", ["event"]):
        for page in (1, 2, 3):
            resp = get(f"{base}/wp-json/wp/v2/{post_type}", params={"per_page": 100, "page": page})
            posts = resp.json()
            if not isinstance(posts, list) or not posts:
                break
            for post in posts:
                fields = _fields(post)
                start, end = _when(fields)
                if start is None:
                    continue
                desc = fields.get("description") or (post.get("excerpt") or {}).get("rendered") \
                    or (post.get("content") or {}).get("rendered", "")
                out.append(make_event(
                    title=clean((post.get("title") or {}).get("rendered", "")),
                    start=start, end=end, url=post.get("link", ""),
                    venue=src.get("venue", ""), description=desc,
                    all_day=start.hour == 0 and start.minute == 0, source=src["name"],
                ))
            if len(posts) < 100:
                break
    return out
