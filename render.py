"""Turn scored events into one self-contained page: docs/index.html."""
from __future__ import annotations

import html
from datetime import datetime

import config

CATEGORY_ICONS = {
    "Food & drink": "🍤", "Happy hours & nightlife": "🍸", "Trivia & games": "🧠", "Markets & shopping": "🛍️", "Outdoors & fitness": "🌿",
    "Festivals & holidays": "🎉", "Music & shows": "🎶", "Arts & learning": "🖼️",
    "Santa & holiday": "🎄", "Parade & festival": "🎉", "STEAM & crafts": "🎨",
    "Animals & nature": "🐢", "Library & storytime": "📚", "Shows & movies": "🎭",
    "Markets": "🧺", "Music & outdoor fun": "🎶", "Family fun": "⭐", "Ongoing": "🔁",
}


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def fmt_range(a, b) -> str:
    if a.month == b.month:
        return f"{a:%b} {a.day}–{b.day}"
    return f"{a:%b} {a.day} – {b:%b} {b.day}"


def fmt_time(ev) -> str:
    if ev.get("ongoing"):
        return ev.get("when_text", "").replace("Through ", "Thru ").split(",", 1)[-1].strip()
    if ev["all_day"]:
        return "All day"
    s = datetime.fromisoformat(ev["start"])

    def t(d):
        return d.strftime("%-I:%M %p").replace(":00", "").replace("AM", "a.m.").replace("PM", "p.m.")
    if ev["end"]:
        e = datetime.fromisoformat(ev["end"])
        if e.date() == s.date() and e > s:
            return f"{t(s)}–{t(e)}"
    return t(s)


def price_badge(ev) -> str:
    p = ev["price"]
    if p == 0:
        return '<span class="badge free">Free</span>'
    if p is None:
        return '<span class="badge muted">Price not listed</span>'
    return f'<span class="badge">From ${p:,.0f}</span>'


def age_badge(ev) -> str:
    if not ev["ages"]:
        return ""
    lo, hi = ev["ages"]
    label = f"Ages {lo}+" if hi >= 99 else (f"Ages {hi} & under" if lo == 0 else f"Ages {lo}–{hi}")
    return f'<span class="badge">{label}</span>'


VISIBLE_PER_GROUP = {"days": 3, "weeks": 3}   # cards shown before "Show more"


def when_text(ev, kind) -> str:
    """'Sat · 10 a.m.', 'Fri, Sat & Sun · 6 p.m.', 'Nightly thru Dec 31', 'Sat Jan 9 · 10 a.m.'"""
    if ev.get("ongoing"):
        return "Ongoing · " + fmt_time(ev)
    s = datetime.fromisoformat(ev["start"])
    dates = [datetime.fromisoformat(d) for d in ev.get("dates") or [ev["start"][:10]]]
    series = ev.get("series_dates") or []
    if kind == "weeks":
        day = f"{s:%a %b} {s.day}"
    elif len(dates) > 1:
        names = [f"{d:%a}" for d in dates]
        day = ", ".join(names[:-1]) + " & " + names[-1] if len(names) <= 3 else f"{names[0]}–{names[-1]}"
    else:
        day = f"{s:%a}"
    later = [d for d in series if d > (ev.get("dates") or [ev["start"][:10]])[-1]]
    if len(series) >= 5 and later:
        last = datetime.fromisoformat(series[-1])
        return f"{day} · {fmt_time(ev)} · runs thru {last:%b} {last.day}"
    return f"{day} · {fmt_time(ev)}"


def card(ev, big=False, kind="days", extra=False) -> str:
    icon = CATEGORY_ICONS.get(ev["category"], "⭐")
    where = ev["venue"] or ev["address"]
    flags = []
    if ev["register"]:
        flags.append('<span class="badge warn">Register ahead</span>')
    if ev["indoor"]:
        flags.append('<span class="badge">Indoor</span>')
    if ev.get("badge"):
        flags.append(f'<span class="badge warn">{esc(ev["badge"])}</span>')
    limit = 240 if big else 150
    desc = ev["description"]
    if len(desc) > limit:
        desc = desc[:limit].rsplit(" ", 1)[0] + "…"
    title = esc(ev["title"])
    title_html = f'<a href="{esc(ev["url"])}" target="_blank" rel="noopener">{title}</a>' if ev["url"] else title
    search = f'{ev["title"]} {where} {ev["category"]} {ev["description"][:200]}'.lower()
    data = (f'data-free="{int(ev["price"] == 0)}" data-indoor="{int(ev["indoor"])}" '
            f'data-register="{int(ev["register"])}" data-tod="{ev.get("tod", "any")}" '
            f'data-cat="{esc(ev["category"])}" data-q="{esc(search)}"')
    cls = "card" + (" big" if big else "") + (" extra" if extra else "")
    return f"""
    <article class="{cls}" {data}>
      <div class="meta"><span class="cat">{icon} {esc(ev['category'])}</span></div>
      <h3>{title_html}</h3>
      <p class="when">{esc(when_text(ev, kind))}</p>
      <p class="where">{esc(where)}{f' · <span class="drive">~{ev["drive_minutes"]} min drive</span>' if where else ''}</p>
      <div class="badges">{price_badge(ev)}{age_badge(ev)}{''.join(flags)}</div>
      {f'<p class="desc">{esc(desc)}</p>' if desc else ''}
      <p class="src">via {esc(ev['source'])}</p>
    </article>"""


def group_html(g, kind) -> str:
    shown = VISIBLE_PER_GROUP[kind]
    icon = CATEGORY_ICONS.get(g["category"], "⭐")
    cards = "".join(card(e, kind=kind, extra=i >= shown) for i, e in enumerate(g["items"]))
    hidden = max(0, len(g["items"]) - shown)
    more = (f'<button class="more" data-n="{hidden}">Show {hidden} more</button>' if hidden else "")
    return (f'<div class="group" data-cat="{esc(g["category"])}">'
            f'<h3 class="group-title">{icon} {esc(g["category"])} <span>{g["total"]}</span></h3>'
            f'<div class="grid">{cards}</div>{more}</div>')


def tab_panel(tab, first) -> str:
    kind = tab["kind"]
    if not tab["count"] and not tab.get("ongoing"):
        body = '<p class="empty">Nothing found for these dates yet — check back after the next refresh.</p>'
    else:
        parts = []
        if tab["top"]:
            parts.append('<section class="top"><h2>Top picks</h2><div class="grid top-grid">'
                         + "".join(card(e, big=True, kind=kind) for e in tab["top"]) + "</div></section>")
        for sec in tab["sections"]:
            if kind == "days":
                d = datetime.fromisoformat(sec["date"])
                heading = f"{d:%A, %B} {d.day}"
            else:
                m = sec["week"]
                heading = f"Week of {m:%B} {m.day}"
            parts.append(f'<section class="day"><h2>{heading}</h2>'
                         + "".join(group_html(g, kind) for g in sec["groups"]) + "</section>")
        body = "".join(parts)
    if tab.get("ongoing"):
        body += ('<section class="day ongoing"><h2>Ongoing &amp; recurring</h2>'
                 '<p class="note">Happy hours, weekly nights and runs that span these dates — '
                 'check which days they run.</p>'
                 + group_html({"category": "Ongoing", "items": tab["ongoing"],
                               "total": len(tab["ongoing"])}, "days") + "</section>")
    return (f'<div class="panel" id="{tab["id"]}" role="tabpanel"{"" if first else " hidden"}>'
            f'{body}<p class="none-match" hidden>No events match your filters.</p></div>')


def page(tabs, generated: datetime, report, p=config, nav=()) -> str:
    buttons = "".join(
        f'<button role="tab" data-tab="{t["id"]}" aria-selected="{"true" if i == 0 else "false"}">'
        f'{esc(t["label"])}<small>{esc(fmt_range(t["start"], t["end"]))} · {t["count"]}</small></button>'
        for i, t in enumerate(tabs))
    panels = "".join(tab_panel(t, i == 0) for i, t in enumerate(tabs))
    cats = sorted({e["category"] for t in tabs for e in t["top"]} |
                  {g["category"] for t in tabs for s in t["sections"] for g in s["groups"]})
    cat_options = "".join(f'<option value="{esc(c)}">{CATEGORY_ICONS.get(c, "⭐")} {esc(c)}</option>'
                          for c in cats)
    working = sum(1 for r in report if r["count"])
    sources = "".join(f'<li>{esc(r["source"])} <span>{r["count"]}</span></li>' for r in report)
    updated = generated.strftime("%a %b %-d, %-I:%M %p").replace("AM", "a.m.").replace("PM", "p.m.")
    nav_html = "".join(
        f'<a href="{esc(href)}"{" aria-current=page" if cur else ""}>{esc(name)}</a>'
        for name, href, cur in nav) if len(nav) > 1 else ""
    return TEMPLATE.format(title=esc(p.SITE_TITLE), tagline=esc(p.SITE_TAGLINE), nav=nav_html,
                           updated=esc(updated), buttons=buttons, panels=panels, sources=sources,
                           cat_options=cat_options, working=working, total=len(report))


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Nunito+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #faf6ee; --card: #ffffff; --ink: #1f2d2b; --soft: #5b6b68; --line: #e7dfd0;
    --marsh: #2f6f62; --marsh-soft: #e3efe9; --coral: #e0714f; --coral-soft: #fbe7df;
    --sun: #f2c14e; --sun-soft: #fdf3d8; --radius: 16px;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink);
         font: 16px/1.5 "Nunito Sans", system-ui, -apple-system, sans-serif; }}
  header {{ background: var(--marsh); color: #fff; padding: 36px 20px 64px; }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 0 20px; }}
  header .wrap {{ padding: 0; }}
  h1 {{ font-family: Fraunces, Georgia, serif; font-size: clamp(30px, 5vw, 44px); margin: 0 0 6px; line-height: 1.1; }}
  header p {{ margin: 0; opacity: .9; }}
  header .updated {{ font-size: 14px; opacity: .75; margin-top: 10px; }}
  .pages {{ display: flex; gap: 8px; margin-bottom: 18px; flex-wrap: wrap; }}
  .pages a {{ color: #fff; text-decoration: none; font-weight: 700; font-size: 14px; padding: 6px 14px;
    border-radius: 999px; border: 1px solid rgba(255,255,255,.45); }}
  .pages a[aria-current] {{ background: #fff; color: var(--marsh); border-color: #fff; }}
  .pages:empty {{ display: none; }}
  .tabs {{ display: flex; gap: 10px; margin-top: -36px; overflow-x: auto; padding-bottom: 4px; }}
  .tabs button {{ flex: 1 0 auto; min-width: 150px; background: var(--card); border: 2px solid transparent;
    border-radius: var(--radius); padding: 12px 16px; font: 700 16px "Nunito Sans", sans-serif; color: var(--ink);
    cursor: pointer; text-align: left; box-shadow: 0 4px 14px rgba(31,45,43,.08); }}
  .tabs button small {{ display: block; font-weight: 600; font-size: 13px; color: var(--soft); }}
  .tabs button[aria-selected="true"] {{ border-color: var(--coral); }}
  .toolbar {{ position: sticky; top: 0; z-index: 5; background: var(--bg); padding: 14px 0 10px;
    margin-top: 8px; border-bottom: 1px solid var(--line); }}
  .search {{ display: flex; gap: 8px; }}
  .search input, .search select {{ font: 600 15px "Nunito Sans", sans-serif; color: var(--ink);
    border: 1px solid var(--line); background: var(--card); border-radius: 12px; padding: 10px 14px; }}
  .search input {{ flex: 1; min-width: 0; }}
  .search select {{ max-width: 46%; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }}
  .filters .sep {{ width: 1px; background: var(--line); margin: 2px 2px; }}
  .filters button {{ border: 1px solid var(--line); background: var(--card); border-radius: 999px; padding: 7px 14px;
    font: 600 14px "Nunito Sans", sans-serif; color: var(--ink); cursor: pointer; }}
  .filters button[aria-pressed="true"] {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
  .filters .clear {{ border-style: dashed; color: var(--soft); }}
  .group {{ margin: 6px 0 22px; }}
  .group-title {{ font-size: 15px; margin: 0 0 10px; color: var(--marsh); }}
  .group-title span {{ font-weight: 600; color: var(--soft); font-size: 13px; margin-left: 4px; }}
  .group .more {{ margin-top: 10px; border: 1px solid var(--line); background: var(--card); border-radius: 999px;
    padding: 7px 16px; font: 700 14px "Nunito Sans", sans-serif; color: var(--marsh); cursor: pointer; }}
  .group:not(.open) .card.extra {{ display: none; }}
  .filtering .card.extra {{ display: flex; }}
  .filtering .group .more {{ display: none; }}
  .card .when {{ margin: 0; font-size: 14px; font-weight: 700; color: var(--ink); }}
  .group .card .meta {{ display: none; }}
  .group .card {{ padding: 14px 16px; gap: 5px; }}
  .group .card h3 {{ font-size: 17px; }}
  .group .card .desc {{ display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
  .card.big .desc {{ display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; }}
  .day > h2 {{ border-top: 2px solid var(--line); padding-top: 18px; }}
  .sources {{ margin-top: 10px; }}
  .sources summary {{ cursor: pointer; font-weight: 700; }}
  .sources ul {{ columns: 3 220px; padding-left: 18px; }}
  .sources li span {{ color: var(--ink); font-weight: 700; }}
  h2 {{ font-family: Fraunces, Georgia, serif; font-size: 22px; margin: 30px 0 12px; }}
  .top h2::before {{ content: "★ "; color: var(--coral); }}
  .grid {{ display: grid; gap: 14px; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); padding: 16px 18px;
    display: flex; flex-direction: column; gap: 6px; }}
  .card.big {{ border: 2px solid var(--sun); background: linear-gradient(180deg, var(--sun-soft), var(--card) 60%); }}
  .card h3 {{ margin: 0; font-size: 18px; line-height: 1.3; }}
  .card.big h3 {{ font-size: 20px; }}
  .card h3 a {{ color: var(--ink); text-decoration: none; }}
  .card h3 a:hover {{ color: var(--marsh); text-decoration: underline; }}
  .meta {{ display: flex; justify-content: space-between; gap: 8px; font-size: 13px; font-weight: 700; color: var(--marsh); }}
  .where {{ margin: 0; font-size: 14px; color: var(--soft); }}
  .drive {{ white-space: nowrap; }}
  .badges {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .badge {{ font-size: 12px; font-weight: 700; padding: 3px 9px; border-radius: 999px; background: var(--marsh-soft); color: var(--marsh); }}
  .badge.free {{ background: #dff3e4; color: #1d7a3a; }}
  .badge.warn {{ background: var(--coral-soft); color: #a8442a; }}
  .badge.muted {{ background: #f0ece4; color: var(--soft); }}
  .desc {{ margin: 2px 0 0; font-size: 14px; }}
  .src {{ margin: auto 0 0; padding-top: 4px; font-size: 12px; color: var(--soft); }}
  .note {{ margin: -6px 0 12px; color: var(--soft); font-size: 14px; }}
  .empty, .none-match {{ background: var(--card); border: 1px dashed var(--line); border-radius: var(--radius);
    padding: 24px; color: var(--soft); text-align: center; margin-top: 24px; }}
  footer {{ margin: 48px 0 32px; font-size: 13px; color: var(--soft); }}
  @media (max-width: 600px) {{
    .tabs button {{ min-width: 0; flex: 1 1 0; padding: 10px; font-size: 14px; }}
    .tabs button small {{ font-size: 11px; }}
    .tabs {{ gap: 6px; }}
    .toolbar {{ position: static; padding-top: 12px; }}
    .search {{ flex-direction: column; }}
    .search input, .search select {{ width: 100%; max-width: none; }}
    .filters {{ flex-wrap: nowrap; overflow-x: auto; padding-bottom: 4px; scrollbar-width: none; }}
    .filters button {{ flex: 0 0 auto; }}
  }}
  [hidden] {{ display: none !important; }}
</style>
</head>
<body>
<header><div class="wrap">
  <nav class="pages">{nav}</nav>
  <h1>{title}</h1>
  <p>{tagline}</p>
  <p class="updated">Updated {updated} · refreshes every 3 hours</p>
</div></header>
<main class="wrap">
  <nav class="tabs" role="tablist">{buttons}</nav>
  <div class="toolbar">
    <div class="search">
      <input type="search" id="q" placeholder="Search events, places…" aria-label="Search events">
      <select id="cat" aria-label="Category"><option value="">All categories</option>{cat_options}</select>
    </div>
    <div class="filters" role="group" aria-label="Filter events">
      <button data-flag="free" aria-pressed="false">Free</button>
      <button data-flag="indoor" aria-pressed="false">Indoor / rainy day</button>
      <button data-flag="register" aria-pressed="false">Register ahead</button>
      <span class="sep"></span>
      <button data-tod="morning" aria-pressed="false">Morning</button>
      <button data-tod="afternoon" aria-pressed="false">Afternoon</button>
      <button data-tod="evening" aria-pressed="false">Evening</button>
      <button class="clear" id="clear" hidden>Clear filters</button>
    </div>
  </div>
  {panels}
  <footer>
    Always confirm times, prices and registration with the organizer before you go.
    <details class="sources"><summary>Sources: {working} of {total} returned events this run</summary><ul>{sources}</ul></details>
  </footer>
</main>
<script>
  const tabs = document.querySelectorAll('[role=tab]');
  const panels = document.querySelectorAll('.panel');
  const q = document.getElementById('q'), cat = document.getElementById('cat');
  const clear = document.getElementById('clear');
  const flags = new Set(), tods = new Set();
  function matches(c, text) {{
    for (const f of flags) if (c.dataset[f] !== '1') return false;
    if (tods.size && c.dataset.tod !== 'any' && !tods.has(c.dataset.tod)) return false;
    if (cat.value && c.dataset.cat !== cat.value) return false;
    if (text && !text.split(/\\s+/).every(w => c.dataset.q.includes(w))) return false;
    return true;
  }}
  function apply() {{
    const text = q.value.trim().toLowerCase();
    const active = !!(text || cat.value || flags.size || tods.size);
    document.body.classList.toggle('filtering', active);
    clear.hidden = !active;
    panels.forEach(p => {{
      let shown = 0;
      p.querySelectorAll('.card').forEach(c => {{
        const ok = matches(c, text);
        c.hidden = !ok; if (ok) shown++;
      }});
      p.querySelectorAll('.group, section').forEach(g => {{
        g.hidden = !g.querySelector('.card:not([hidden])');
      }});
      p.querySelector('.none-match').hidden = shown > 0 || !p.querySelector('.card');
    }});
  }}
  function show(id) {{
    tabs.forEach(t => t.setAttribute('aria-selected', t.dataset.tab === id));
    panels.forEach(p => p.hidden = p.id !== id);
    history.replaceState(null, '', '#' + id);
  }}
  tabs.forEach(t => t.addEventListener('click', () => show(t.dataset.tab)));
  document.querySelectorAll('[data-flag],[data-tod]').forEach(b => b.addEventListener('click', () => {{
    const set = b.dataset.flag ? flags : tods, key = b.dataset.flag || b.dataset.tod;
    set.has(key) ? set.delete(key) : set.add(key);
    b.setAttribute('aria-pressed', set.has(key));
    apply();
  }}));
  q.addEventListener('input', apply);
  cat.addEventListener('change', apply);
  clear.addEventListener('click', () => {{
    flags.clear(); tods.clear(); q.value = ''; cat.value = '';
    document.querySelectorAll('[data-flag],[data-tod]').forEach(b => b.setAttribute('aria-pressed', 'false'));
    apply();
  }});
  document.querySelectorAll('.group .more').forEach(b => b.addEventListener('click', () => {{
    const g = b.closest('.group'), open = g.classList.toggle('open');
    b.textContent = open ? 'Show less' : `Show ${{b.dataset.n}} more`;
  }}));
  if (location.hash && document.getElementById(location.hash.slice(1))) show(location.hash.slice(1));
</script>
</body>
</html>
"""
