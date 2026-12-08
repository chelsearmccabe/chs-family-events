"""Springshare LibCal (Charleston County Public Library and many other libraries).

LibCal's calendar page loads its event list from a public JSON endpoint;
this reads the same list, page by page.
"""
from __future__ import annotations

from .common import get, make_event

PER_PAGE = 100
MAX_PAGES = 10


def fetch(src: dict) -> list[dict]:
    base = src["url"].rstrip("/")
    skip = {a.lower() for a in src.get("audiences_skip", [])}
    out = []
    for page in range(1, MAX_PAGES + 1):
        data = get(f"{base}/ajax/calendar/list", params={
            "c": src.get("calendar_id", -1), "date": "0000-00-00", "perpage": PER_PAGE,
            "page": page, "audience": "", "cats": "", "camps": "", "inc": 0,
        }, headers={"X-Requested-With": "XMLHttpRequest", "Referer": f"{base}/calendar"}).json()
        results = data.get("results") or []
        for e in results:
            audiences = [a.get("name", "") for a in e.get("audiences") or []]
            # Drop teen/adult-only programs; keep anything that also lists kids or families.
            if audiences and all(a.lower() in skip for a in audiences):
                continue
            branch = e.get("campus") or e.get("calendar") or ""
            venue = e.get("location") or ""
            if branch and "library" not in branch.lower():
                branch = f"{branch} Library"
            extra = " ".join(x for x in (
                ("Audience: " + ", ".join(audiences)) if audiences else "",
                ("Category: " + e["categories"]) if e.get("categories") else "",
                "Registration required." if e.get("registration") else "",
            ) if x)
            out.append(make_event(
                title=e.get("title"),
                start=e.get("startdt"), end=e.get("enddt"),
                all_day=e.get("all_day", False),
                url=e.get("url", ""),
                venue=", ".join(x for x in (venue, branch) if x),
                description=f"{e.get('description', '')} {extra}",
                price_text=e.get("registration_cost") or "Free",
                source=src["name"],
            ))
        if len(results) < PER_PAGE or page * PER_PAGE >= int(data.get("total_results") or 0):
            break
    return out
