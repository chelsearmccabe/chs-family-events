"""Turn scored events into one self-contained page: docs/index.html."""
from __future__ import annotations

import html
from datetime import datetime

import config

CATEGORY_ICONS = {
    "Food & drink": "🍤", "Happy hours & nightlife": "🍸", "Markets & shopping": "🛍️", "Outdoors & fitness": "🌿",
    "Festivals & holidays": "🎉", "Music & shows": "🎶", "Arts & learning": "🖼️",
    "Santa & holiday": "🎄", "Parade & festival": "🎉", "STEAM & crafts": "🎨",
    "Animals & nature": "🐢", "Library & storytime": "📚", "Shows & movies": "🎭",
    "Markets": "🧺", "Music & outdoor fun": "🎶", "Family fun": "⭐",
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


def card(ev, big=False) -> str:
    s = datetime.fromisoformat(ev["start"])
    icon = CATEGORY_ICONS.get(ev["category"], "⭐")
    where = ev["venue"] or ev["address"]
    flags = []
    if ev["register"]:
        flags.append('<span class="badge warn">Register ahead</span>')
    if ev["indoor"]:
        flags.append('<span class="badge">Indoor</span>')
    if ev.get("badge"):
        flags.append(f'<span class="badge warn">{esc(ev["badge"])}</span>')
    desc = ev["description"]
    if len(desc) > (260 if big else 160):
        desc = desc[: (260 if big else 160)].rsplit(" ", 1)[0] + "…"
    title = esc(ev["title"])
    title_html = f'<a href="{esc(ev["url"])}" target="_blank" rel="noopener">{title}</a>' if ev["url"] else title
    data = (f'data-free="{int(ev["price"] == 0)}" data-indoor="{int(ev["indoor"])}" '
            f'data-register="{int(ev["register"])}"')
    return f"""
    <article class="card{' big' if big else ''}" {data}>
      <div class="meta"><span class="cat">{icon} {esc(ev['category'])}</span>
        <span class="when">{"Ongoing" if ev.get("ongoing") else f"{s:%a}"} · {esc(fmt_time(ev))}</span></div>
      <h3>{title_html}</h3>
      <p class="where">{esc(where)}{f' · <span class="drive">~{ev["drive_minutes"]} min drive</span>' if where else ''}</p>
      <div class="badges">{price_badge(ev)}{age_badge(ev)}{''.join(flags)}</div>
      {f'<p class="desc">{esc(desc)}</p>' if desc else ''}
      <p class="src">via {esc(ev['source'])}</p>
    </article>"""


def tab_panel(tab, first) -> str:
    events = tab["events"]
    if not events and not tab.get("ongoing"):
        body = '<p class="empty">Nothing found for these dates yet — check back after the next refresh.</p>'
    else:
        top_ids = {id(e) for e in tab["top"]}
        top = "".join(card(e, big=True) for e in tab["top"])
        days, cur = [], None
        for e in events:
            if id(e) in top_ids:
                continue
            d = datetime.fromisoformat(e["start"]).date()
            if d != cur:
                if cur is not None:
                    days.append("</div></section>")
                days.append(f'<section class="day"><h2>{d:%A, %B} {d.day}</h2><div class="grid">')
                cur = d
            days.append(card(e))
        if cur is not None:
            days.append("</div></section>")
        body = (f'<section class="top"><h2>Top picks</h2><div class="grid top-grid">{top}</div></section>'
                + "".join(days))
    if tab.get("ongoing"):
        body += ('<section class="day ongoing"><h2>Ongoing &amp; recurring</h2>'
                 '<p class="note">Happy hours, weekly nights and runs that span these dates — '
                 'check which days they run.</p><div class="grid">'
                 + "".join(card(e) for e in tab["ongoing"]) + "</div></section>")
    return (f'<div class="panel" id="{tab["id"]}" role="tabpanel"{"" if first else " hidden"}>'
            f'{body}<p class="none-match" hidden>No events match that filter.</p></div>')


def page(tabs, generated: datetime, report, p=config, nav=()) -> str:
    buttons = "".join(
        f'<button role="tab" data-tab="{t["id"]}" aria-selected="{"true" if i == 0 else "false"}">'
        f'{esc(t["label"])}<small>{esc(fmt_range(t["start"], t["end"]))} · {len(t["events"])}</small></button>'
        for i, t in enumerate(tabs))
    panels = "".join(tab_panel(t, i == 0) for i, t in enumerate(tabs))
    sources = " · ".join(f'{esc(r["source"])} ({r["count"]})' for r in report)
    updated = generated.strftime("%a %b %-d, %-I:%M %p").replace("AM", "a.m.").replace("PM", "p.m.")
    nav_html = "".join(
        f'<a href="{esc(href)}"{" aria-current=page" if cur else ""}>{esc(name)}</a>'
        for name, href, cur in nav) if len(nav) > 1 else ""
    return TEMPLATE.format(title=esc(p.SITE_TITLE), tagline=esc(p.SITE_TAGLINE), nav=nav_html,
                           updated=esc(updated), buttons=buttons, panels=panels, sources=sources)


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
  .filters {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 22px 0 6px; }}
  .filters button {{ border: 1px solid var(--line); background: var(--card); border-radius: 999px; padding: 7px 14px;
    font: 600 14px "Nunito Sans", sans-serif; color: var(--ink); cursor: pointer; }}
  .filters button[aria-pressed="true"] {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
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
  .meta .when {{ color: var(--soft); white-space: nowrap; }}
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
  <div class="filters" role="group" aria-label="Filter events">
    <button data-filter="all" aria-pressed="true">All</button>
    <button data-filter="free" aria-pressed="false">Free</button>
    <button data-filter="indoor" aria-pressed="false">Indoor / rainy day</button>
    <button data-filter="register" aria-pressed="false">Register ahead</button>
  </div>
  {panels}
  <footer>
    Always confirm times, prices and registration with the organizer before you go.<br>
    Sources checked this run: {sources}
  </footer>
</main>
<script>
  const tabs = document.querySelectorAll('[role=tab]');
  const panels = document.querySelectorAll('.panel');
  let filter = 'all';
  function apply() {{
    panels.forEach(p => {{
      let shown = 0;
      p.querySelectorAll('.card').forEach(c => {{
        const ok = filter === 'all' || c.dataset[filter] === '1';
        c.hidden = !ok; if (ok) shown++;
      }});
      p.querySelectorAll('section').forEach(s => {{
        s.hidden = !s.querySelector('.card:not([hidden])');
      }});
      const nm = p.querySelector('.none-match');
      if (nm) nm.hidden = shown > 0 || !p.querySelector('.card');
    }});
  }}
  function show(id) {{
    tabs.forEach(t => t.setAttribute('aria-selected', t.dataset.tab === id));
    panels.forEach(p => p.hidden = p.id !== id);
    history.replaceState(null, '', '#' + id);
  }}
  tabs.forEach(t => t.addEventListener('click', () => show(t.dataset.tab)));
  document.querySelectorAll('[data-filter]').forEach(b => b.addEventListener('click', () => {{
    filter = b.dataset.filter;
    document.querySelectorAll('[data-filter]').forEach(x => x.setAttribute('aria-pressed', x === b));
    apply();
  }}));
  if (location.hash && document.getElementById(location.hash.slice(1))) show(location.hash.slice(1));
</script>
</body>
</html>
"""
