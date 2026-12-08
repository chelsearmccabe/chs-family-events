"""Shared helpers: the event record every source returns, plus parsing utilities."""
from __future__ import annotations

import html
import re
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
        "description": clean(description)[:600],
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


def clean(text) -> str:
    if not text:
        return ""
    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get(url, **kwargs):
    headers = {"User-Agent": config.USER_AGENT, **kwargs.pop("headers", {})}
    resp = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT, **kwargs)
    resp.raise_for_status()
    return resp


def now_local() -> datetime:
    return datetime.now(TZ)
