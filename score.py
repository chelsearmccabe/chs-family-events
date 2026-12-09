"""Figure out what each event is, whether it fits the kids, and how good a pick it is.

score = category_weight × age_fit × drive × price × day × attended_before
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

import config

AGE_RANGE = re.compile(r"ages?\s*(\d{1,2})\s*(?:[-–—]|to)\s*(\d{1,2})", re.I)
AGE_PLUS = re.compile(r"ages?\s*(\d{1,2})\s*(?:\+|and up|and older)", re.I)
AGE_UNDER = re.compile(r"(?:ages?\s*)?(\d{1,2})\s*(?:and under|& under)", re.I)
GRADES = re.compile(r"grades?\s*(k|\d{1,2})\s*[-–—]\s*(\d{1,2})", re.I)
DOLLARS = re.compile(r"\$\s*(\d+(?:\.\d{2})?)")

INDOOR = ["library", "museum", "aquarium", "theatre", "theater", "indoor", "gallery",
          "studio", "auditorium", "coliseum", "lowe's", "michaels", "community center",
          "gaillard center", "arts center", "music hall"]
REGISTER = ["register", "registration", "reserve", "reservation", "rsvp", "tickets required",
            "sign up", "signup", "book ahead", "advance tickets", "preregister"]
FREE_WORDS = ["free", "complimentary", "no cost", "no charge"]


def has(text, keywords):
    """Whole-word match, so 'park' doesn't match 'parking'."""
    return any(re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", text) for k in keywords)


def has_unnegated(text, keywords):
    """Like has(), but ignores 'no signup', 'not required', etc."""
    for k in keywords:
        for m in re.finditer(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", text):
            before = text[max(0, m.start() - 30):m.start()]
            after = text[m.end():m.end() + 15]
            if not re.search(r"\b(no|not|without)\b", before) and "not required" not in after:
                return True
    return False


def _text(ev):
    return " ".join([ev["title"], ev["venue"], ev["address"], ev["description"],
                     ev["price_text"]]).lower()


def categorize(ev, text, p=config):
    """Title decides first; if the title says nothing, use the full listing."""
    for hay in (ev["title"].lower(), text):
        best, weight = None, 0.0
        for name, cat in p.CATEGORIES.items():
            if cat["weight"] > weight and has(hay, cat["keywords"]):
                best, weight = name, cat["weight"]
        if best:
            return best, weight
    if p.KID_FRIENDLY_KEYWORDS and has(text, p.KID_FRIENDLY_KEYWORDS):
        return "Family fun", p.KID_SIGNAL_DEFAULT_WEIGHT
    return None, 0.0


def age_range(text):
    """Return (min_age, max_age) if the listing states one, else None."""
    m = AGE_RANGE.search(text)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = GRADES.search(text)
    if m:
        lo = 0 if m.group(1).lower() == "k" else int(m.group(1))
        return lo + 5, int(m.group(2)) + 6
    m = AGE_PLUS.search(text)
    if m:
        return int(m.group(1)), 99
    m = AGE_UNDER.search(text)
    if m and "free" not in text[max(0, m.start() - 25):m.start()]:
        return 0, int(m.group(1))
    return None


def age_fit(ages, p=config):
    if p.KID_MIN_AGE is None:           # all-around page: no kids' window
        if ages and ages[1] <= p.KIDS_ONLY_MAX_AGE:
            return p.KIDS_ONLY_MULTIPLIER
        return 1.0
    if ages is None:
        return 0.9
    lo, hi = ages
    overlap = min(hi, p.KID_MAX_AGE) - max(lo, p.KID_MIN_AGE)
    if overlap < 0:
        return 0.0
    span = p.KID_MAX_AGE - p.KID_MIN_AGE
    return 0.75 + 0.25 * min(1.0, (overlap + 1) / (span + 1)) if span else 1.0


def price(ev, text):
    pt = ev["price_text"].lower()
    if any(w in pt for w in FREE_WORDS) or pt.strip() in ("0", "$0", "$0.00"):
        return 0.0
    m = DOLLARS.search(pt) or DOLLARS.search(text)
    if m:
        return float(m.group(1))
    if re.search(r"\bfree\b", text) and "free parking" not in text:
        return 0.0
    return None


def drive_minutes(ev, p=config):
    hay = f"{ev['venue']} {ev['address']} {ev['title']} {ev['description']}".lower()
    for needle, minutes in p.AREA_DRIVE_MINUTES:
        if needle in hay:
            return minutes
    return p.UNKNOWN_DRIVE_MINUTES


def audience_fit(ev, p=config):
    """Library programs list audiences (Children, Teens, Adults…)."""
    aud = [a.lower() for a in ev.get("audiences") or []]
    if not aud:
        return 1.0
    if p.SKIP_AUDIENCES and all(a in {x.lower() for x in p.SKIP_AUDIENCES} for a in aud):
        return 0.0
    if p.KIDS_ONLY_AUDIENCES and all(a in {x.lower() for x in p.KIDS_ONLY_AUDIENCES} for a in aud):
        return p.KIDS_ONLY_MULTIPLIER
    return 1.0


def enrich(ev, max_drive=None, multiplier=1.0, badge=None, p=config):
    """Add category, ages, price, drive time, flags and score. Returns None to drop.
    `p` is the page's settings: config (family page) or allround (all-around page)."""
    ev = dict(ev)                       # each page scores its own copy
    text = _text(ev)
    if has(text, p.EXCLUDED_KEYWORDS):
        return None
    cat_text = text if p.CATEGORIZE_ON_VENUE else " ".join(
        [ev["title"], ev["description"], ev["price_text"]]).lower()
    category, weight = categorize(ev, cat_text, p)
    if category is None:
        return None
    ages = age_range(text)
    fit = age_fit(ages, p) * audience_fit(ev, p)
    if p.KIDS_ONLY_KEYWORDS and fit > p.KIDS_ONLY_MULTIPLIER and has(
            ev["title"].lower(), p.KIDS_ONLY_KEYWORDS):      # title says it's for kids
        fit = p.KIDS_ONLY_MULTIPLIER
    if fit == 0:
        return None
    minutes = drive_minutes(ev, p)
    if minutes > max(max_drive or 0, p.MAX_DRIVE_MINUTES):
        return None

    start = datetime.fromisoformat(ev["start"])
    hour = None if ev["all_day"] else start.hour
    cost = price(ev, text)
    day = 0.9 if ev.get("ongoing") else p.day_multiplier(start.weekday(), hour)
    score = weight * fit * p.drive_multiplier(minutes) * p.price_multiplier(cost) * day
    score *= multiplier
    if any(a.lower() in text for a in p.ATTENDED_BEFORE):
        score *= p.ATTENDED_BEFORE_DAMPEN

    ev.update({
        "category": category,
        "ages": ages,
        "price": cost,
        "drive_minutes": minutes,
        "indoor": has(f"{ev['title']} {ev['venue']}".lower(), INDOOR),
        "register": has_unnegated(text, REGISTER),
        "score": round(min(score, 1.0), 2),
        "badge": badge,
    })
    return ev if ev["score"] >= p.MIN_SCORE else None


# ---------------------------------------------------------------------------
# Time windows
# ---------------------------------------------------------------------------
def weekend_of(day: date) -> tuple[date, date]:
    """Friday–Sunday of the weekend that `day` falls in or comes before."""
    if day.weekday() == 6:      # Sunday: still this weekend
        friday = day - timedelta(days=2)
    elif day.weekday() == 5:    # Saturday
        friday = day - timedelta(days=1)
    else:
        friday = day + timedelta(days=(4 - day.weekday()) % 7)
    return friday, friday + timedelta(days=2)


def windows(today: date):
    fri, sun = weekend_of(today)
    next_fri, next_sun = fri + timedelta(days=7), sun + timedelta(days=7)
    return [
        {"id": "this-weekend", "label": "This weekend", "start": fri, "end": sun},
        {"id": "next-weekend", "label": "Next weekend", "start": next_fri, "end": next_sun},
        {"id": "weekdays", "label": "Weekdays", "start": today, "end": next_fri - timedelta(days=1),
         "weekdays_only": True},
    ]


def bucket(events, today: date, p=config):
    out = []
    for w in windows(today):
        picks, ongoing = [], []
        for ev in events:
            d = datetime.fromisoformat(ev["start"]).date()
            if ev.get("ongoing"):
                if d <= w["end"] and datetime.fromisoformat(ev["end"]).date() >= w["start"]:
                    ongoing.append(ev)
                continue
            if not (w["start"] <= d <= w["end"]):
                continue
            if w.get("weekdays_only") and d.weekday() >= 4:
                continue
            picks.append(ev)
        picks.sort(key=lambda e: e["start"])
        top, titles = [], set()
        for e in sorted(picks, key=lambda e: -e["score"]):   # one per title in Top picks
            if e["title"].lower() not in titles:
                top.append(e)
                titles.add(e["title"].lower())
            if len(top) == p.TOP_PICKS:
                break
        ongoing.sort(key=lambda e: -e["score"])
        out.append({**w, "events": picks, "top": top, "ongoing": ongoing})
    return out
