from . import calendar, libcal, manual, rss
from .common import get, make_event
from .ical import parse_ics


def _ical_feed(src):
    return parse_ics(get(src["url"]).text, src["name"])


FETCHERS = {
    "calendar": calendar.fetch,
    "ical": _ical_feed,
    "libcal": libcal.fetch,
    "rss": rss.fetch,
    "manual": manual.fetch,
}

# Why each source returned what it did on the last run (filled in by fetchers).
NOTES = calendar.NOTES
