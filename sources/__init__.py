from . import calendar, manual
from .common import get, make_event
from .ical import parse_ics


def _ical_feed(src):
    return parse_ics(get(src["url"]).text, src["name"])


FETCHERS = {
    "calendar": calendar.fetch,
    "ical": _ical_feed,
    "manual": manual.fetch,
}
