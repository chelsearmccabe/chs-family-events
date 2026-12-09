# Charleston Family Events

A self-updating page of family outings around Johns Island and the Charleston
area, for kids ages 4–10. Every 3 hours it checks local event calendars, keeps
what fits, scores it, and publishes a fresh page on GitHub Pages.

## How it works

1. **Fetch.** `sources/` reads each calendar in `config.SOURCES`. The generic
   fetcher (`sources/calendar.py`) tries the common ways sites publish events —
   the WordPress *Events Calendar* API, an iCal feed, or event data embedded in
   the page — so most sites need only a URL, not custom code.
2. **Hand-added events.** Anything you find on a flyer or Facebook goes in
   `data/manual_events.csv` (one row per event). You can edit it right on GitHub.
3. **Score** (`score.py`). Each event gets a category, an age range (read from
   phrases like "ages 5–12" or "grades 1–5"), a price, a drive time from Johns
   Island, and flags for *Indoor* and *Register ahead*. Then:

   ```
   score = category weight × age fit × drive time × price × day of week
   ```

   Adult-only events, events outside ages 4–10, and anything more than ~50
   minutes away are dropped.
4. **Render** (`render.py`) writes the pages: tabs for this weekend, next weekend,
   weekdays and "Coming up" (the next 3 months, by week). Each tab has 3 top picks,
   then each day (or week) grouped by category, with the best 3 shown and the rest
   behind "Show more". Events that repeat on several days appear once ("Fri, Sat &
   Sun · runs thru Dec 28"). Search, a category menu, and Free / Indoor / Register
   ahead / Morning / Afternoon / Evening filters work across everything.
5. **GitHub Actions** (`.github/workflows/update.yml`) runs all of this every
   3 hours and saves the new page.

## Sources

About 70 calendars across Charleston County and Summerville are listed in `config.SOURCES`, grouped as: family aggregators
(Charleston Moms, Kidding Around Charleston, CHS for Less…), official tourism and
town calendars, libraries/museums/attractions, holiday guides, Eventbrite area
searches, volunteer groups and venues. Social media (e.g. #christmasincharleston)
is discovery-only: check the organizer's announcement, then add the event to
`data/manual_events.csv`.

The page footer and `docs/events.json` show how many events each source returned
on the latest run; a 0 means that site needs a dedicated reader in `sources/`.

## Two pages

Every run builds two pages from the same events:

- **Family** (`docs/index.html`): settings in `config.py`, kids ages 4–10 near Johns Island.
- **Everything** (`docs/all/index.html`): settings in `allround.py`. Food & drink, markets and
  outdoors rank first, the whole Charleston area, all-ages events only.

`allround.py` starts from `config.py` and changes only what differs. To add a third
page, copy `allround.py`, give it a new `PAGE_PATH`, and add it to `PAGES` in `main.py`.

## Changing what shows up

Everything is in `config.py`:

| Setting | What it does |
|---|---|
| `KID_MIN_AGE`, `KID_MAX_AGE` | The age window events must overlap |
| `AREA_DRIVE_MINUTES`, `MAX_DRIVE_MINUTES` | Drive times from home; how far is too far |
| `CATEGORIES` | Kinds of events and how much each counts (raise a weight to see more) |
| `EXCLUDED_KEYWORDS` | Words that hide an event completely |
| `ATTENDED_BEFORE` | Recurring events you've done, ranked a bit lower |
| `price_multiplier`, `day_multiplier` | How price and day/time affect the score |
| `SOURCES` | Which calendars to check |

## Adding an event by hand

Open `data/manual_events.csv` on GitHub, click the pencil, and add a line:

```
Santa at the Farm,2026-12-19 10:00,2026-12-19 13:00,Legare Farms,Johns Island SC 29455,Free,https://example.com,Hayrides and photos with Santa,
```

Columns: `title, start, end, venue, address, price, url, description, source, repeat, until`.
Save, and the page rebuilds within a minute or two.

For something that repeats, like a favorite happy hour, enter the first date and times once
and set `repeat` to `weekdays`, `weekends`, `daily` or `weekly` (`until` is optional):

```
Oyster Happy Hour,2026-12-07 16:00,2026-12-07 18:00,Bowens Island Restaurant,Bowens Island SC,$1 oysters,,Half-price drinks,,weekdays,2027-03-31
```

## Publishing on GitHub Pages (one time)

1. Push this folder to a GitHub repository.
2. **Settings → Actions → General → Workflow permissions →** *Read and write* → Save.
3. **Settings → Pages →** Source: *Deploy from a branch* → `main` → `/docs` → Save.
4. **Actions → Refresh events → Run workflow.** When it's green, the page is at
   `https://<your-username>.github.io/<repo-name>/`.

## Running it yourself

```bash
pip install -r requirements.txt
python3 main.py --sample --today 2026-12-08   # preview with sample events, no internet
python3 main.py                               # real run
```

`docs/events.json` shows every kept event with its score and how many events
each source returned — the first place to look when a source stops working.
