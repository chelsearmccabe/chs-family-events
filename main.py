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
from sources import FETCHERS, NOTES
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
            NOTES[src["name"]] = f"error: {type(exc).__name__}: {str(exc)[:120]}"
            got = []
        note = NOTES.get(src["name"]) or ("ok" if got else "no events")
        report.append({"source": src["name"], "count": len(got), "note": note})
        events.extend(got)
    return events, report


def load_sample():
    raw = json.loads((ROOT / "data" / "sample_events.json").read_text())
    return [make_event(**e) for e in raw], [{"source": "Sample data", "count": len(raw)}]


def _norm(title):
    return re.sub(r"[^a-z0-9]", "", title.lower())


def dedupe(events):
    """Same event listed by two sources: same day, and one title starts like the other."""
    out = []
    for ev in sorted((e for e in events if e["start"]), key=lambda e: -len(e["description"])):
        t, day = _norm(ev["title"]), ev["start"][:10]
        dup = False
        for kept in out:
            if kept["start"][:10] != day:
                continue
            k = _norm(kept["title"])
            short, long_ = sorted((t, k), key=len)
            same_time = kept["start"][11:16] == ev["start"][11:16] or ev["all_day"] or kept["all_day"]
            if short and len(short) >= 8 and long_.startswith(short[:max(8, int(len(short) * .8))]) and same_time:
                dup = True
                break
        if not dup:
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

    by_name = {s["name"]: s for s in config.SOURCES}
    kept = []
    for ev in dedupe(raw):
        d = datetime.fromisoformat(ev["start"]).date()
        if today <= d <= horizon:
            src = by_name.get(ev["source"], {})
            enriched = score.enrich(ev, src.get("max_drive_minutes"),
                                    src.get("score_multiplier", 1.0), src.get("badge"))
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
