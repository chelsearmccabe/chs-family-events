"""Settings for Charleston Family Events.

Almost everything you'd want to tune lives here. Edit, save, and the next
run (or `python3 main.py`) picks it up.
"""

SITE_TITLE = "Charleston Family Events"
SITE_TAGLINE = "Family outings around Johns Island & the Lowcountry · ages 4–10"
TIMEZONE = "America/New_York"

# ---------------------------------------------------------------------------
# Kids' ages. Events whose listed age range overlaps this window score full
# marks; events clearly outside it are dropped.
# ---------------------------------------------------------------------------
KID_MIN_AGE = 4
KID_MAX_AGE = 10

# ---------------------------------------------------------------------------
# Home base and rough drive times (minutes) from Johns Island.
# Matching is a case-insensitive substring search on venue + address.
# First match wins, so list specific places before general ones.
# ---------------------------------------------------------------------------
AREA_DRIVE_MINUTES = [
    ("johns island", 5), ("john's island", 5), ("29455", 5),
    ("wadmalaw", 15), ("kiawah", 20), ("seabrook", 20), ("freshfields", 20),
    ("james island", 15), ("29412", 15), ("maybank", 10),
    ("folly", 25), ("29439", 25),
    ("west ashley", 20), ("29414", 20), ("29407", 20), ("ashley river", 25),
    ("ravenel", 25), ("hollywood", 25),
    ("downtown", 25), ("meeting street", 25), ("king street", 25), ("29401", 25), ("29403", 25),
    ("mount pleasant", 35), ("mt. pleasant", 35), ("mt pleasant", 35), ("29464", 35), ("patriots point", 35),
    ("north charleston", 35), ("29405", 35), ("29406", 35), ("29418", 35),
    ("daniel island", 40), ("isle of palms", 45), ("sullivan", 40),
    ("summerville", 50), ("goose creek", 50),
    ("brookgreen", 120), ("murrells inlet", 120), ("myrtle beach", 120),
    ("charleston", 25),  # generic fallback
]
MAX_DRIVE_MINUTES = 50          # farther than this is dropped
UNKNOWN_DRIVE_MINUTES = 30      # assumed when no area matches


def drive_multiplier(minutes: int) -> float:
    """Closer = better. Full score within 15 min, tapering after."""
    if minutes <= 15:
        return 1.0
    if minutes <= 25:
        return 0.9
    if minutes <= 35:
        return 0.78
    return 0.65


# ---------------------------------------------------------------------------
# Categories: keyword → weight. An event takes the highest-weighted category
# it matches. Raise a weight to see more of that kind of thing.
# ---------------------------------------------------------------------------
CATEGORIES = {
    "Santa & holiday": {
        "weight": 1.0,
        "keywords": ["santa", "mrs. claus", "grinch", "elf", "christmas", "holiday lights",
                     "festival of lights", "menorah", "hanukkah", "snow queen", "gingerbread",
                     "nutcracker", "halloween", "trick-or-treat", "trunk or treat", "easter egg",
                     "egg hunt", "pumpkin"],
    },
    "Parade & festival": {
        "weight": 0.95,
        "keywords": ["parade", "festival", "fair", "carnival", "fireworks", "block party"],
    },
    "STEAM & crafts": {
        "weight": 0.95,
        "keywords": ["steam", "stem", "science", "crafts", "make a craft", "craft project", "lego", "build", "kids club",
                     "workshop", "art room", "paint", "weaving", "fossil", "decorate", "trolley car"],
    },
    "Animals & nature": {
        "weight": 0.95,
        "keywords": ["aquarium", "zoo", "animal", "farm", "nature", "garden", "wildlife",
                     "park", "beach", "dolphin", "horse", "pony", "birds", "turtle", "u-pick"],
    },
    "Library & storytime": {
        "weight": 0.9,
        "keywords": ["storytime", "story time", "library", "storytelling", "read",
                     "pokémon", "pokemon", "book club", "books"],
    },
    "Shows & movies": {
        "weight": 0.85,
        "keywords": ["theatre", "theater", "musical", "ballet", "puppet", "movie", "film",
                     "on stage", "live on stage", "magic show", "concert", "chorus", "caroling"],
    },
    "Markets": {
        "weight": 0.7,
        "keywords": ["market", "farmers market", "craft show", "artisan", "makers"],
    },
    "Music & outdoor fun": {
        "weight": 0.65,
        "keywords": ["live music", "band", "oysters", "cruise", "skating", "playground"],
    },
}

# Events with no category but clear kid signals still get this weight.
KID_SIGNAL_DEFAULT_WEIGHT = 0.75

KID_FRIENDLY_KEYWORDS = [
    "kids", "kid-friendly", "children", "child", "family", "families", "all ages",
    "toddler", "preschool", "elementary", "grades", "ages ", "storytime", "santa",
]

# Drop entirely if any of these appear.
EXCLUDED_KEYWORDS = [
    "21+", "21 and over", "18+", "adults only", "adult only", "bar crawl", "pub crawl",
    "wine tasting", "beer tasting", "burlesque", "comedy roast", "drag brunch",
    "haunted house", "high-scare", "speed dating", "singles",
]

# Recurring things you've already done — they score a bit lower.
ATTENDED_BEFORE = []
ATTENDED_BEFORE_DAMPEN = 0.8


# ---------------------------------------------------------------------------
# Price and day-of-week.
# ---------------------------------------------------------------------------
def price_multiplier(price):
    """price is None (unknown), 0 (free), or a number in dollars per person."""
    if price is None:
        return 0.85
    if price == 0:
        return 1.05            # small bonus for free
    if price <= 15:
        return 0.95
    if price <= 35:
        return 0.85
    if price <= 60:
        return 0.75
    return 0.65


def day_multiplier(weekday: int, hour) -> float:
    """weekday: Mon=0 … Sun=6. hour: 0–23 or None."""
    if weekday in (5, 6):                       # Sat / Sun
        return 1.0
    if weekday == 4:                            # Friday
        return 1.0 if (hour is None or hour >= 15) else 0.8
    # Mon–Thu: after-school/evening is fine, school-hours less so
    return 0.8 if (hour is None or hour >= 15) else 0.6


# Score cutoffs
MIN_SCORE = 0.45      # below this, events are hidden
TOP_PICKS = 3

# ---------------------------------------------------------------------------
# Sources. Each entry is tried in order; failures are logged and skipped.
#
#   type "calendar": a page or feed. The fetcher tries, in order:
#       1. The Events Calendar (WordPress) JSON API
#       2. An iCal feed (ical_url, or the page + "?ical=1")
#       3. Event data embedded in the page (schema.org JSON-LD)
#   type "ical":     a direct .ics feed URL
#   type "manual":   data/manual_events.csv — add anything by hand
# ---------------------------------------------------------------------------
SOURCES = [
    {"name": "Manual picks", "type": "manual", "path": "data/manual_events.csv"},

    # 1. Family activities and local event aggregators
    {"name": "Charleston Moms", "type": "calendar", "url": "https://charlestonmoms.com/calendar/"},
    {"name": "Charleston Moms Network", "type": "calendar", "url": "https://charlestonmomsnetwork.com/calendar/"},
    {"name": "Kidding Around Charleston", "type": "calendar", "url": "https://kiddingaroundcharleston.com/"},
    {"name": "Charleston with Kids", "type": "calendar", "url": "https://charlestonwithkids.com/"},
    {"name": "Littles in the Lowcountry", "type": "calendar", "url": "https://littlesinthelowcountry.com/"},
    {"name": "Lowcountry Little Ones", "type": "calendar", "url": "https://lowcountrylittleones.com/events"},
    {"name": "CHS for Less", "type": "calendar", "url": "https://chsforless.com/"},
    {"name": "CHS Today", "type": "rss", "url": "https://6amcity.com/sc/charleston/events/feed.xml"},
    {"name": "Charleston City Paper", "type": "calendar", "url": "https://charlestoncitypaper.com/"},
    {"name": "City Paper Tickets", "type": "calendar", "url": "https://citypapertickets.com/"},
    {"name": "Charleston Magazine", "type": "calendar", "url": "https://charlestonmag.com/"},

    # 2. Official tourism and community calendars
    # Blocks automated visitors; kept in case that changes.
    {"name": "Explore Charleston", "type": "calendar", "url": "https://www.charlestoncvb.com/events/"},
    {"name": "Experience Mount Pleasant", "type": "calendar", "url": "https://experiencemountpleasant.com/events/"},
    {"name": "Mount Pleasant Made", "type": "calendar", "url": "https://mountpleasantmade.com/holiday/"},
    {"name": "Freshfields Village", "type": "calendar", "url": "https://freshfieldsvillage.com/events/"},
    {"name": "Visit Folly Beach", "type": "calendar", "url": "https://visitfolly.com/annual-events/"},
    {"name": "City of Folly Beach", "type": "calendar", "url": "https://www.cityoffollybeach.com/"},
    {"name": "Town of James Island", "type": "calendar", "url": "https://www.jamesislandsc.us/town-hall/town-calendar"},
    {"name": "Daniel Island POA", "type": "calendar", "url": "https://www.dipoa.com/"},
    {"name": "Charleston County Parks", "type": "rss", "url": "https://www.ccprc.com/event/rss/"},
    {"name": "The Refinery CHS", "type": "calendar", "url": "https://www.therefinerychs.com/"},

    # Libraries, museums and attractions your monthly docs use often
    {"name": "Charleston County Library", "type": "libcal", "url": "https://ccplsc.libcal.com",
     "audiences_skip": ["Teens", "Adults", "Seniors"]},
    {"name": "Charleston Museum", "type": "calendar", "url": "https://www.charlestonmuseum.org/events/"},
    {"name": "SC Aquarium", "type": "calendar", "url": "https://scaquarium.org/calendar-of-events"},
    # Many resort activities are for resort guests and property owners only.
    {"name": "Kiawah Island Resort", "type": "calendar", "url": "https://kiawahresort.com/events/",
     "score_multiplier": 0.8, "badge": "Resort guests — check access"},

    # 3. Holiday and Christmas
    {"name": "Christmas in Charleston", "type": "calendar", "url": "https://www.christmasincharleston.com/events/"},
    {"name": "The Charleston Santa", "type": "calendar", "url": "https://thecharlestonsanta.com/"},
    # Worth-the-drive: kept even though it's ~2 hours away
    {"name": "Brookgreen Gardens", "type": "calendar", "url": "https://www.brookgreen.org/events/",
     "max_drive_minutes": 150},

    # 4. Event discovery and ticket platforms
    {"name": "Eventbrite — Charleston", "type": "calendar", "url": "https://www.eventbrite.com/d/sc--charleston/events/"},
    {"name": "Eventbrite — West Ashley", "type": "calendar", "url": "https://www.eventbrite.com/d/sc--charleston/west-ashley/"},
    {"name": "Eventbrite — Johns Island", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/johns-island/"},
    {"name": "Eventbrite — James Island", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/james-island/"},
    {"name": "Eventbrite — Folly Beach", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/folly-beach/"},
    {"name": "Eventbrite — Wadmalaw", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/wadmalaw-island/"},

    # 5. Volunteer opportunities
    {"name": "Conservancy of the Sea Islands", "type": "calendar", "url": "https://conservancyoftheseaislands.org/"},
    {"name": "CHS Today Volunteer Guide", "type": "calendar",
     "url": "https://6amcity.com/sc/charleston/things-to-do/volunteer-opportunities-charleston-sc"},

    # 6. Venues
    {"name": "Tattooed Moose", "type": "calendar", "url": "https://www.tattooedmoose.com/"},

    # Not fetched automatically (check by hand, then add to data/manual_events.csv):
    #   Instagram #christmasincharleston, Charleston Moms Network Linktree,
    #   Christmas in Charleston "Spread the Joy" statue map, Palmetto Parents (URL unconfirmed)
]

DAYS_AHEAD = 21          # how far ahead to keep events
REQUEST_TIMEOUT = 15
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
