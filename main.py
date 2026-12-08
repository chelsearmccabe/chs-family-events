"""Run the whole pipeline: fetch → dedupe → score → render → write docs/.

    python3 main.py                      # live run (what GitHub Actions does)
    python3 main.py --sample             # use data/sample_events.json, no internet needed
    python3 main.py --sample --today 2026-12-08
"""
from __future__ import annotations

import argparse
import json
import logging
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import config
import render
import score
from sources import FETCHERS
from sources.common import make_event, now_local

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
log = logging.getLogger("main")


def fetch_all():
    events, report = [], []
    for src in config.SOURCES:
        fetcher = FETCHERS.get(src["type"])
        if not fetcher:
            log.warning("Unknown source type %s", src["type"])
            continue
        try:
            got = fetcher(src)
        except Exception as exc:  # noqa: BLE001 — one broken source never stops the run
            log.warning("%s failed: %s", src["name"], exc)
            got = []
        report.append({"source": src["name"], "count": len(got)})
        events.extend(got)
    return events, report


def load_sample():
    raw = json.loads((ROOT / "data" / "sample_events.json").read_text())
    return [make_event(**e) for e in raw], [{"source": "Sample data", "count": len(raw)}]


def dedupe(events):
    seen, out = {}, []
    for ev in events:
        if not ev["start"]:
            continue
        key = (re.sub(r"[^a-z0-9]", "", ev["title"].lower())[:40], ev["start"][:10])
        if key in seen:
            prev = seen[key]   # keep the richer record
            if len(ev["description"]) > len(prev["description"]):
                out[out.index(prev)] = ev
                seen[key] = ev
            continue
        seen[key] = ev
        out.append(ev)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--today", help="YYYY-MM-DD (for testing)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    today = date.fromisoformat(args.today) if args.today else now_local().date()
    raw, report = load_sample() if args.sample else fetch_all()
    horizon = today + timedelta(days=config.DAYS_AHEAD)

    max_drive = {s["name"]: s.get("max_drive_minutes") for s in config.SOURCES}
    kept = []
    for ev in dedupe(raw):
        d = datetime.fromisoformat(ev["start"]).date()
        if today <= d <= horizon:
            enriched = score.enrich(ev, max_drive.get(ev["source"]))
            if enriched:
                kept.append(enriched)
    log.info("%d raw events → %d kept", len(raw), len(kept))

    tabs = score.bucket(kept, today)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(render.page(tabs, now_local(), report), encoding="utf-8")
    (DOCS / "events.json").write_text(json.dumps(
        {"generated": now_local().isoformat(), "sources": report, "events": kept},
        indent=2, default=str), encoding="utf-8")
    log.info("Wrote docs/index.html")


if __name__ == "__main__":
    main()
