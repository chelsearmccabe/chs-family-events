"""Restaurants and bars whose websites run on Popmenu (e.g. Charleston Sports Pub).

The events page embeds its data as `window.POPMENU_APOLLO_STATE = {...}`:
CalendarEvent records with a date (startAt), times in seconds after midnight
(startTime/endTime), which locations host it, and weekly repeat flags.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta

import config
from .common import TZ, get, make_event, now_local

STATE = re.compile(r"window\.POPMENU_APOLLO_STATE\s*=\s*")
WEEKDAYS = ["isMonday", "isTuesday", "isWednesday", "isThursday", "isFriday", "isSaturday", "isSunday"]


def _state(html: str) -> dict:
    m = STATE.search(html)
    if not m:
        return {}
    data, _ = json.JSONDecoder().raw_decode(html[m.end():])
    return data


def _deref(state, obj):
    if isinstance(obj, dict) and "__ref" in obj:
        return state.get(obj["__ref"], {})
    return obj or {}


def _locations(state, ev):
    out = []
    for ref in ev.get("calendarEventSelectedLocations") or []:
        sel = _deref(state, ref)
        loc = _deref(state, sel.get("location"))
        if loc:
            out.append(loc)
    return out


def _dates(ev, horizon: date):
    """The event's date, or every matching weekday for weekly repeats."""
    try:
        first = date.fromisoformat(ev["startAt"][:10])
    except (KeyError, ValueError, TypeError):
        return []
    days = [i for i, k in enumerate(WEEKDAYS) if ev.get(k)]
    if (ev.get("recurringType") or "").lower() != "weekly" or not days:
        return [first]
    last = horizon
    if ev.get("endAt"):
        try:
            last = min(horizon, date.fromisoformat(ev["endAt"][:10]))
        except ValueError:
            pass
    today = now_local().date()
    d, out = max(first, today), []
    while d <= last:
        if d.weekday() in days:
            out.append(d)
        d += timedelta(days=1)
    return out


def _at(day: date, seconds):
    if seconds is None:
        return None
    return datetime(day.year, day.month, day.day, tzinfo=TZ) + timedelta(seconds=int(seconds))


def fetch(src: dict) -> list[dict]:
    page = src["url"]
    state = _state(get(page).text)
    horizon = now_local().date() + timedelta(days=config.DAYS_AHEAD)
    skip_cities = {c.lower() for c in src.get("skip_locations", [])}
    out = []
    for ev in state.values():
        if not isinstance(ev, dict) or ev.get("__typename") != "CalendarEvent":
            continue
        if ev.get("isPastEvent") or ev.get("isSecret"):
            continue
        locs = [l for l in _locations(state, ev)
                if (l.get("city") or "").lower() not in skip_cities
                and (l.get("name") or "").lower() not in skip_cities] or [{}]
        if src.get("skip_locations") and locs == [{}] and _locations(state, ev):
            continue                       # only held at skipped (far-away) locations
        for day in _dates(ev, horizon):
            for loc in locs:
                where = ", ".join(x for x in (
                    f"{src.get('venue_prefix', '')}{loc.get('name', '')}".strip(),
                    loc.get("streetAddress"), loc.get("city"), loc.get("postalCode")) if x)
                link = ev.get("externalLinkUrl") or (page.split("/events")[0] + (ev.get("calendarEventPageUrl") or ""))
                out.append(make_event(
                    title=ev.get("name", ""),
                    start=_at(day, ev.get("startTime")) or datetime(day.year, day.month, day.day, tzinfo=TZ),
                    end=_at(day, ev.get("endTime")),
                    all_day=bool(ev.get("isAllDay")) or ev.get("startTime") is None,
                    url=link, venue=where, description=ev.get("description", ""),
                    price_text="Tickets" if ev.get("isPaidTicketed") else "",
                    source=src["name"],
                ))
    return out
