"""Shared helpers: the event record every source returns, plus parsing utilities."""
from __future__ import annotations

import html
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
from dateutil import parser as dateparser

import config

TZ = ZoneInfo(config.TIMEZONE)


def make_event(*, title, start, end=None, url="", venue="", address="",
               description="", price_text="", source="", all_day=False):
    """Normalize one event into a plain dict. start/end are datetimes or strings."""
    start_dt = to_local(start)
    end_dt = to_local(end) if end else None
    return {
        "title": clean(title),
        "start": start_dt.isoformat() if start_dt else None,
        "end": end_dt.isoformat() if end_dt else None,
        "all_day": bool(all_day),
        "url": (url or "").strip(),
        "venue": clean(venue),
        "address": clean(address),
        "description": tidy_description(clean(description))[:600],
        "price_text": clean(price_text),
        "source": source,
    }


def to_local(value):
    if value is None or value == "":
        return None
    if isinstance(value, str):
        try:
            value = dateparser.parse(value)
        except (ValueError, OverflowError):
            return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=TZ)
    return value.astimezone(TZ)


JUNK = [
    re.compile(r"\bEvent Type:\s*[^:]*?(?=\s+[A-Z][a-z]+:|$)"),     # Holy City Sinner labels
    re.compile(r"\b(?:Holiday|Link|Website|Tickets|More info):\s*(?:No\b|Yes\b)?\s*"),
    re.compile(r"https?://\S+"),                                     # bare web addresses
    re.compile(r"\b(?:Read more|Learn more|Click here|View on site|More details)\b[.…]*", re.I),
    re.compile(r"[👉📍🎟️🎫]+"),
]


def tidy_description(text: str) -> str:
    """Strip labels, bare links and 'read more' clutter some feeds put in descriptions."""
    for pattern in JUNK:
        text = pattern.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip(" -–—|:")


def clean(text) -> str:
    if not text:
        return ""
    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


DEAD_HOSTS: set[str] = set()   # sites that timed out or refused this run — skip further calls


def get(url, **kwargs):
    """GET with a browser-like identity and one retry for slow or flaky sites."""
    host = url.split("/")[2] if "://" in url else url
    if host in DEAD_HOSTS:
        raise requests.ConnectionError(f"{host} already unreachable this run")
    headers = {"User-Agent": config.USER_AGENT,
               "Accept": "text/html,application/xhtml+xml,application/json,*/*;q=0.8",
               "Accept-Language": "en-US,en;q=0.9", **kwargs.pop("headers", {})}
    for attempt in (1, 2):
        try:
            resp = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT, **kwargs)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt == 1:
                time.sleep(3)
                continue
            resp.raise_for_status()
            return resp
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2:
                DEAD_HOSTS.add(host)
                raise
            time.sleep(3)


def now_local() -> datetime:
    return datetime.now(TZ)
