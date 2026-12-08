"""Minimal iCalendar (.ics) reader — enough for public event feeds."""
from __future__ import annotations

from datetime import datetime

from dateutil import parser as dateparser

from .common import TZ, make_event


def _unfold(text: str) -> list[str]:
    lines = []
    for raw in text.splitlines():
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def _unescape(value: str) -> str:
    return (value.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",")
            .replace("\\;", ";").replace("\\\\", "\\"))


def _parse_dt(params: str, value: str):
    all_day = "VALUE=DATE" in params.upper() or (len(value) == 8 and value.isdigit())
    if all_day:
        return datetime.strptime(value[:8], "%Y%m%d").replace(tzinfo=TZ), True
    dt = dateparser.parse(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)  # floating or TZID times: treat as local
    return dt, False


def parse_ics(text: str, source: str) -> list[dict]:
    events, cur = [], None
    for line in _unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {}
            continue
        if line == "END:VEVENT":
            if cur and cur.get("start"):
                events.append(make_event(
                    title=cur.get("SUMMARY", "Untitled"),
                    start=cur["start"], end=cur.get("end"),
                    url=cur.get("URL", ""),
                    venue=cur.get("LOCATION", ""),
                    description=cur.get("DESCRIPTION", ""),
                    source=source, all_day=cur.get("all_day", False),
                ))
            cur = None
            continue
        if cur is None or ":" not in line:
            continue
        key_part, value = line.split(":", 1)
        key, _, params = key_part.partition(";")
        key = key.upper()
        if key in ("DTSTART", "DTEND"):
            try:
                dt, all_day = _parse_dt(params, value)
            except (ValueError, OverflowError):
                continue
            cur["start" if key == "DTSTART" else "end"] = dt
            if key == "DTSTART":
                cur["all_day"] = all_day
        elif key in ("SUMMARY", "DESCRIPTION", "LOCATION", "URL"):
            cur[key] = _unescape(value)
    return events
