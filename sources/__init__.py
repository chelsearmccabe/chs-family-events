from . import calendar, fullcalendar, libcal, manual, popmenu, revize, rss, runsignup, venue_ical, wprest
from .common import get, make_event
from .ical import parse_ics


def _ical_feed(src):
    """One feed ("url") or several ("urls"), e.g. a city's Events + Recreation calendars."""
    out, errors = [], []
    for url in src.get("urls") or [src["url"]]:
        try:
            out.extend(parse_ics(get(url).text, src["name"]))
        except Exception as exc:  # noqa: BLE001 — one dead feed shouldn't sink the others
            errors.append(f"{url.split('/')[2]}: {type(exc).__name__}")
    if not out and errors:
        raise RuntimeError("; ".join(errors))
    return out


FETCHERS = {
    "calendar": calendar.fetch,
    "ical": _ical_feed,
    "libcal": libcal.fetch,
    "revize": revize.fetch,
    "fullcalendar": fullcalendar.fetch,
    "wprest": wprest.fetch,
    "venue_ical": venue_ical.fetch,
    "runsignup": runsignup.fetch,
    "popmenu": popmenu.fetch,
    "rss": rss.fetch,
    "manual": manual.fetch,
}

# Why each source returned what it did on the last run (filled in by fetchers).
NOTES = calendar.NOTES
