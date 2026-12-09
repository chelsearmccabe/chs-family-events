"""Generic calendar fetcher.

Most event sites are built on a handful of systems. Rather than one custom
scraper per site, this tries the common ones in order and keeps the first
that returns events:

  1. The Events Calendar (WordPress plugin) REST API
  2. An iCal feed
  3. schema.org Event data embedded in the page (JSON-LD)

If a site needs something special later, add a dedicated file in sources/.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import timedelta
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

import config
from .common import get, make_event, now_local
from .ical import parse_ics

log = logging.getLogger(__name__)


NOTES: dict[str, str] = {}   # source name -> what happened (shown in events.json)


def fetch(src: dict) -> list[dict]:
    name, url = src["name"], src.get("url", "")
    tried = []
    for method in (_tribe_api, _ical, _jsonld, _discover):
        try:
            events = method(src)
        except Exception as exc:  # noqa: BLE001 — any failure just means "try the next way"
            tried.append(f"{method.__name__.strip('_')}: {_short(exc)}")
            continue
        if events:
            NOTES[name] = f"ok via {method.__name__.strip('_')}"
            log.info("%s: %d events via %s", name, len(events), method.__name__.strip("_"))
            return events
        tried.append(f"{method.__name__.strip('_')}: none")
    NOTES[name] = "; ".join(tried)
    log.warning("%s: no events (%s)", name, NOTES[name])
    return []


def _short(exc) -> str:
    resp = getattr(exc, "response", None)
    if resp is not None:
        return f"HTTP {resp.status_code}"
    return type(exc).__name__


def _discover(src):
    """Look on the page for a calendar feed or an events page, then read that."""
    page_url = src["url"]
    soup = BeautifulSoup(get(page_url).text, "html.parser")
    host = urlparse(page_url).netloc.replace("www.", "")
    feeds, pages = [], []
    for a in soup.find_all(["a", "link"], href=True):
        href = urljoin(page_url, a["href"].replace("webcal://", "https://"))
        low = href.lower()
        if any(k in low for k in (".ics", "ical=1", "ical_subscribe", "/ical", "outlook-ical")):
            feeds.append(href)
        elif (urlparse(href).netloc.replace("www.", "") == host
              and re.search(r"/(events?|calendar|things-to-do)(/|$|\?)", urlparse(href).path + "/")
              and href.rstrip("/") != page_url.rstrip("/")):
            pages.append(href)
    for feed in dict.fromkeys(feeds):
        resp = get(feed)
        if "BEGIN:VCALENDAR" in resp.text[:500]:
            events = parse_ics(resp.text, src["name"])
            if events:
                return events
    for page in list(dict.fromkeys(pages))[:2]:
        sub = {**src, "url": page, "ical_url": None}
        for method in (_ical, _jsonld):
            try:
                events = method(sub)
            except Exception:  # noqa: BLE001
                continue
            if events:
                return events
    return []


def _tribe_api(src):
    parts = urlparse(src["url"])
    base = f"{parts.scheme}://{parts.netloc}"
    start = now_local().date()
    end = start + timedelta(days=config.DAYS_AHEAD)
    api = f"{base}/wp-json/tribe/events/v1/events"
    out, page = [], 1
    while page <= 12:
        data = get(api, params={"start_date": str(start), "end_date": str(end),
                                "per_page": 50, "page": page}).json()
        for e in data.get("events", []):
            venue = e.get("venue") or {}
            if isinstance(venue, list):
                venue = venue[0] if venue else {}
            address = ", ".join(x for x in (venue.get("address"), venue.get("city"),
                                            venue.get("zip")) if x)
            out.append(make_event(
                title=e.get("title"), start=e.get("start_date"), end=e.get("end_date"),
                url=e.get("url"), venue=venue.get("venue", ""), address=address,
                description=e.get("description", ""), price_text=e.get("cost", ""),
                source=src["name"], all_day=e.get("all_day", False),
            ))
        if not data.get("next_rest_url"):
            break
        page += 1
    return out


def _ical(src):
    url = src.get("ical_url") or (src["url"].rstrip("/") + "/?ical=1")
    resp = get(url)
    if "BEGIN:VCALENDAR" not in resp.text[:500]:
        return []
    return parse_ics(resp.text, src["name"])


def _jsonld(src):
    """Event data embedded in the page. With "pages": N, also reads ?page=2…N
    (Eventbrite search results come 20 to a page)."""
    out = _jsonld_page(src, src["url"])
    for n in range(2, (src.get("pages") or 1) + 1):
        sep = "&" if "?" in src["url"] else "?"
        try:
            more = _jsonld_page(src, f"{src['url']}{sep}page={n}")
        except Exception:  # noqa: BLE001 — keep what we have if a later page fails
            break
        if not more:
            break
        out.extend(more)
    return out


def _jsonld_page(src, url):
    soup = BeautifulSoup(get(url).text, "html.parser")
    out = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        for item in _walk(data):
            t = item.get("@type")
            types = t if isinstance(t, list) else [t]
            if not any(str(x).endswith("Event") for x in types) or not item.get("startDate"):
                continue
            loc = item.get("location") or {}
            if isinstance(loc, list):
                loc = loc[0] if loc else {}
            addr = loc.get("address", "") if isinstance(loc, dict) else ""
            if isinstance(addr, dict):
                addr = ", ".join(str(addr.get(k, "")) for k in
                                 ("streetAddress", "addressLocality", "postalCode") if addr.get(k))
            offers = item.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            price = offers.get("price", "") if isinstance(offers, dict) else ""
            out.append(make_event(
                title=item.get("name"), start=item["startDate"], end=item.get("endDate"),
                url=urljoin(url, item.get("url", "") or ""),
                venue=loc.get("name", "") if isinstance(loc, dict) else str(loc),
                address=addr, description=item.get("description", ""),
                price_text=("$" + str(price)) if price not in ("", None) else "",
                source=src["name"],
            ))
    return out


def _walk(data):
    if isinstance(data, list):
        for x in data:
            yield from _walk(x)
    elif isinstance(data, dict):
        yield data
        for key in ("@graph", "itemListElement", "item", "subEvent"):
            if key in data:
                yield from _walk(data[key])
