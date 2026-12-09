"""Races (5Ks, fun runs, walks) from RunSignup's public race search."""
from __future__ import annotations

from datetime import timedelta

import config
from .common import get, make_event, now_local

API = "https://runsignup.com/Rest/races"


def fetch(src: dict) -> list[dict]:
    today = now_local().date()
    end = today + timedelta(days=config.DAYS_AHEAD)
    out, seen = [], set()
    for city in src.get("cities", ["Charleston"]):
        data = get(API, params={
            "format": "json", "events": "T", "state": src.get("state", "SC"), "city": city,
            "start_date": today.isoformat(), "end_date": end.isoformat(),
            "results_per_page": 100, "only_partners": "F",
        }).json()
        for item in data.get("races", []):
            race = item.get("race", item)
            if race.get("race_id") in seen:
                continue
            seen.add(race.get("race_id"))
            addr = race.get("address") or {}
            location = ", ".join(x for x in (addr.get("street"), addr.get("city"), addr.get("zipcode")) if x)
            for ev in race.get("events") or [{}]:
                start = ev.get("start_time") or race.get("next_date")
                if not start:
                    continue
                name = race.get("name", "")
                if ev.get("name") and ev["name"].lower() not in name.lower():
                    name = f"{name} — {ev['name']}"
                out.append(make_event(
                    title=name, start=start, end=ev.get("end_time"),
                    url=race.get("url", ""), venue=location, address=location,
                    description=(race.get("description") or "") + " Race / fun run.",
                    price_text=str(ev.get("registration_periods", [{}])[0].get("race_fee", ""))
                    if ev.get("registration_periods") else "",
                    source=src["name"],
                ))
    return out
