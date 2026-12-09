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
PAGE_PATH = ""                # the family page is the site's front page
NAV_LABEL = "Family"          # its link at the top of each page
# Library programs whose only audiences are these are left off this page.
SKIP_AUDIENCES = ["Teens", "Adults", "Seniors"]
KIDS_ONLY_AUDIENCES = []
KIDS_ONLY_KEYWORDS = []       # (used by the all-around page)
CATEGORIZE_ON_VENUE = True    # "…Library" in the venue makes it a library event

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
    ("bowens island", 15), ("ladson", 45), ("hanahan", 40),
    ("cane bay", 60), ("moncks corner", 60),
    ("brookgreen", 120), ("murrells inlet", 120), ("myrtle beach", 120),
    ("charleston", 25),  # generic fallback
]
# Elsewhere in South Carolina — statewide searches like Eventbrite's include these.
# Only checked against an event's address, after the local list above finds nothing,
# so "Aiken-Rhett House, Charleston" still counts as Charleston.
FAR_DRIVE_MINUTES = [
    ("walterboro", 55), ("edisto", 60), ("st. george", 60), ("georgetown", 80),
    ("pawleys island", 100), ("orangeburg", 90), ("beaufort", 90), ("saint helena", 95),
    ("st. helena", 95), ("bluffton", 110), ("hilton head", 120), ("okatie", 100),
    ("hardeeville", 110), ("columbia", 120), ("lexington", 130), ("irmo", 130),
    ("neeses", 100), ("santee", 75), ("sumter", 120), ("florence", 120), ("aiken", 150),
    ("conway", 120), ("surfside", 120), ("north myrtle", 130), ("little river", 140),
    ("rock hill", 180), ("fort mill", 180), ("lake wylie", 180), ("greenville", 210),
    ("greer", 210), ("spartanburg", 210), ("boiling springs", 210), ("anderson", 220),
    ("clemson", 220), ("simpsonville", 210), ("savannah", 120), ("charlotte", 200),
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
                     "festival of lights", "tree lighting", "menorah", "hanukkah", "snow queen", "gingerbread",
                     "nutcracker", "halloween", "trick-or-treat", "trunk or treat", "easter egg",
                     "egg hunt", "pumpkin"],
    },
    "Parade & festival": {
        "weight": 0.95,
        "keywords": ["parade", "festival", "fair", "carnival", "fireworks", "block party",
                     "fun run", "kids run", "kids' run", "kids fun run", "family walk", "1 mile"],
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
    # drinking-focused events (bars, pop-up bars, tastings, tours)
    "bar", "pop-up bar", "popup bar", "cocktail", "cocktails", "tipsy", "boozy", "happy hour",
    "mimosa", "mimosas", "margarita", "bourbon", "whiskey", "tequila", "spirits", "wine",
    "winery", "vineyard", "sip and", "sip &", "sip n", "sip 'n", "pub", "tavern", "brunch crawl",
    "bottle release", "bottle signing", "tap takeover", "21 & up", "21 and up",
    # government calendars
    "city council", "town council", "committee", "commission", "board of zoning",
    "zoning appeals", "public hearing", "planning commission", "agenda", "office hours",
    "cancelled", "canceled", "garbage", "recycling collection", "city offices closed",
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
    {"name": "Kidding Around Charleston", "type": "calendar", "url": "https://kiddingaroundcharleston.com/"},
    {"name": "Lowcountry Little Ones", "type": "calendar", "url": "https://lowcountrylittleones.com/events"},
    {"name": "CHS Today", "type": "rss", "url": "https://6amcity.com/sc/charleston/events/feed.xml"},
    {"name": "Charleston City Paper", "type": "calendar", "url": "https://charlestoncitypaper.com/"},
    {"name": "City Paper Tickets", "type": "calendar", "url": "https://citypapertickets.com/"},
    {"name": "Charleston Magazine", "type": "calendar", "url": "https://charlestonmag.com/"},

    # 2. Official tourism and community calendars
    {"name": "Experience Mount Pleasant", "type": "calendar", "url": "https://experiencemountpleasant.com/events/"},
    {"name": "Mount Pleasant Made", "type": "calendar", "url": "https://mountpleasantmade.com/holiday/"},
    {"name": "Freshfields Village", "type": "calendar", "url": "https://freshfieldsvillage.com/events/"},
    {"name": "Visit Folly Beach", "type": "calendar", "url": "https://visitfolly.com/annual-events/"},
    {"name": "Daniel Island POA", "type": "calendar", "url": "https://www.dipoa.com/"},
    {"name": "Charleston County Parks", "type": "rss", "url": "https://www.ccprc.com/event/rss/"},
    {"name": "The Refinery CHS", "type": "calendar", "url": "https://www.therefinerychs.com/"},

    # Event discovery and ticket platforms (some runs get blocked; that's OK)
    {"name": "Eventbrite — Charleston", "type": "calendar", "url": "https://www.eventbrite.com/d/sc--charleston/events/", "pages": 30},
    {"name": "Eventbrite — West Ashley", "type": "calendar", "url": "https://www.eventbrite.com/d/sc--charleston/west-ashley/", "pages": 5},
    {"name": "Eventbrite — Johns Island", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/johns-island/", "pages": 50},
    {"name": "Eventbrite — James Island", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/james-island/", "pages": 5},
    {"name": "Eventbrite — Folly Beach", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/folly-beach/", "pages": 5},
    {"name": "Eventbrite — Wadmalaw", "type": "calendar", "url": "https://www.eventbrite.com/d/united-states--south-carolina/wadmalaw-island/", "pages": 5},
    {"name": "Holy City Sinner", "type": "ical", "urls": [
        "https://www.trumba.com/calendars/holycitysinner.ics",
        "https://www.trumba.com/calendars/holy-city-sinner.ics",
        "https://mylonews.trumba.com/calendars/holycitysinner.ics"]},
    {"name": "Explore Charleston", "type": "calendar", "url": "https://www.charlestoncvb.com/events/"},
    {"name": "Charleston Moms Network", "type": "calendar", "url": "https://charlestonmomsnetwork.com/calendar/"},
    {"name": "Christmas in Charleston", "type": "calendar", "url": "https://www.christmasincharleston.com/events/"},
    {"name": "Conservancy of the Sea Islands", "type": "calendar", "url": "https://conservancyoftheseaislands.org/"},
    {"name": "Charleston Museum", "type": "calendar", "url": "https://www.charlestonmuseum.org/events/"},

    # City and town calendars (meetings and room bookings are skipped)
    {"name": "City of Folly Beach", "type": "revize", "url": "https://www.cityoffollybeach.com",
     "webspace": "follybeachsc", "revize_host": "//builder1.revize.com"},
    {"name": "City of North Charleston", "type": "revize", "url": "https://www.northcharleston.org",
     "webspace": "cityofnorthcharleston", "revize_host": "//cms2.revize.com"},
    {"name": "Town of James Island", "type": "fullcalendar", "url": "https://www.jamesislandsc.us",
     "venue": "Town of James Island, 1122 Dills Bluff Rd, James Island 29412"},
    {"name": "City of Isle of Palms", "type": "fullcalendar", "url": "https://www.isleofpalms.gov",
     "venue": "Isle of Palms"},
    {"name": "Town of Mount Pleasant", "type": "ical", "urls": [
        f"https://www.tompsc.com/common/modules/iCalendar/iCalendar.aspx?catID={c}&feed=calendar"
        for c in (14, 27, 34, 41)]},   # Main, Recreation, Recreation Programs, Police Youth Programs
    # Covers Johns Island, West Ashley and Daniel Island
    {"name": "City of Charleston", "type": "ical", "urls": [
        f"https://www.charleston-sc.gov/common/modules/iCalendar/iCalendar.aspx?catID={c}&feed=calendar"
        for c in (37, 22, 23, 25)]},   # Events, Recreation, Cultural Affairs, Keep Charleston Beautiful

    {"name": "Town of Summerville", "type": "ical", "urls": [
        f"https://www.summervillesc.gov/common/modules/iCalendar/iCalendar.aspx?catID={c}&feed=calendar"
        for c in (29, 31, 14)]},   # Approved Special Events, Parks & Rec Programs, Main
    {"name": "Summerville DREAM", "type": "calendar", "url": "https://summervilledream.org/events/"},
    {"name": "What's Up Summerville", "type": "calendar", "url": "https://www.whatsupsummerville.com/events/"},
    {"name": "Town of Kiawah Island", "type": "calendar", "url": "https://www.kiawahisland.org/events/"},
    {"name": "Town of Seabrook Island", "type": "calendar", "url": "https://www.townofseabrookisland.org/events.html"},
    {"name": "Town of Sullivan's Island", "type": "calendar", "url": "https://sullivansisland-sc.com/calendar"},

    # Venues and theaters
    {"name": "North Charleston Coliseum & PAC", "type": "venue_ical",
     "url": "https://www.northcharlestoncoliseumpac.com",
     "month_url": "{base}/events/calendar/{year}/{month}?v=2&detail_partial=modules%2Fevents%2Fpartials%2Ffull_page_calendar_event_item",
     "venue": "North Charleston Coliseum & PAC, 5001 Coliseum Dr, North Charleston 29418"},
    {"name": "Charleston Gaillard Center", "type": "calendar", "url": "https://gaillardcenter.org/events/"},
    {"name": "Charleston Music Hall", "type": "calendar", "url": "https://charlestonmusichall.com/calendar/"},
    {"name": "Charleston Stage", "type": "calendar", "url": "https://www.charlestonstage.com/"},
    {"name": "Pour House", "type": "calendar", "url": "https://charlestonpourhouse.com/"},
    {"name": "Charleston Symphony", "type": "calendar", "url": "https://www.charlestonsymphony.org/events/"},
    {"name": "Palmetto City Ballet", "type": "calendar", "url": "https://palmettocityballet.org/"},
    {"name": "Woolfe Street Playhouse", "type": "calendar", "url": "https://www.woolfestreetplayhouse.com/"},
    {"name": "Gibbes Museum of Art", "type": "calendar", "url": "https://www.gibbesmuseum.org/events/"},
    {"name": "Charleston Library Society", "type": "calendar", "url": "https://charlestonlibrarysociety.org/events/"},

    # Attractions, gardens, farms and animals
    {"name": "Children's Museum of the Lowcountry", "type": "calendar", "url": "https://explorecml.org/events/"},
    {"name": "Charleston Animal Society", "type": "calendar", "url": "https://charlestonanimalsociety.org/events/"},
    {"name": "Charleston Parks Conservancy", "type": "calendar", "url": "https://www.charlestonparksconservancy.org/calendar/"},
    {"name": "Patriots Point", "type": "calendar", "url": "https://www.patriotspoint.org/events"},
    {"name": "Middleton Place", "type": "calendar", "url": "https://www.middletonplace.org/news-and-events/events/"},
    {"name": "Magnolia Plantation", "type": "calendar", "url": "https://www.magnoliaplantation.com/events/"},
    {"name": "Drayton Hall", "type": "calendar", "url": "https://www.draytonhall.org/events/"},
    {"name": "Boone Hall Plantation", "type": "wprest", "url": "https://boonehallplantation.com",
     "post_types": ["special_event", "education_program"],
     "venue": "Boone Hall Plantation, Mount Pleasant 29464"},
    {"name": "Charleston Tea Garden", "type": "calendar", "url": "https://www.charlestonteagarden.com/events"},
    {"name": "Full Circle Farm", "type": "calendar", "url": "https://fullcirclefarm.cc/"},
    {"name": "Sea Island Farmers Market", "type": "calendar", "url": "https://www.seaislandfarmersmarket.com/"},
    {"name": "Lowcountry Local First", "type": "calendar", "url": "https://lowcountrylocalfirst.org/events/"},

    # Food, drink and breweries
    {"name": "Firefly Distillery", "type": "wprest", "url": "https://fireflydistillery.com",
     "post_types": ["event"], "venue": "Firefly Distillery, 6775 Bears Bluff Rd, Wadmalaw Island 29487"},
    {"name": "Holy City Brewing", "type": "calendar", "url": "https://holycitybrewing.com/"},
    {"name": "Edmund's Oast Brewing", "type": "calendar", "url": "https://www.edmundsoast.com/events"},
    {"name": "Low Tide Brewing", "type": "calendar", "url": "https://lowtidebrewing.com/events/"},

    {"name": "Charleston Sports Pub", "type": "popmenu", "url": "https://www.charlestonsportspub.com/events",
     "venue_prefix": "Charleston Sports Pub ", "skip_locations": ["Greenville", "Clemson"]},

    # Races, fun runs and walks
    {"name": "RunSignup races", "type": "runsignup",
     "cities": ["Charleston", "Mount Pleasant", "North Charleston", "Johns Island", "James Island",
                "Folly Beach", "Isle of Palms", "Kiawah Island", "Daniel Island", "Summerville"]},

    # Libraries, museums and attractions your monthly docs use often
    {"name": "Charleston County Library", "type": "libcal", "url": "https://ccplsc.libcal.com"},
    {"name": "SC Aquarium", "type": "calendar", "url": "https://scaquarium.org/calendar-of-events"},
    # Many resort activities are for resort guests and property owners only.
    {"name": "Kiawah Island Resort", "type": "calendar", "url": "https://kiawahresort.com/events/",
     "score_multiplier": 0.8, "badge": "Resort guests — check access"},

    # 3. Holiday and Christmas
    {"name": "The Charleston Santa", "type": "calendar", "url": "https://thecharlestonsanta.com/"},
    # Worth-the-drive: kept even though it's ~2 hours away
    {"name": "Brookgreen Gardens", "type": "calendar", "url": "https://www.brookgreen.org/events/",
     "max_drive_minutes": 150},


    # 5. Volunteer opportunities
    {"name": "CHS Today Volunteer Guide", "type": "calendar",
     "url": "https://6amcity.com/sc/charleston/things-to-do/volunteer-opportunities-charleston-sc"},

    # 6. Venues
    {"name": "Tattooed Moose", "type": "calendar", "url": "https://www.tattooedmoose.com/"},

    # Not fetched automatically (check by hand, then add to data/manual_events.csv):
    #   Social / no feed: Instagram #christmasincharleston, Charleston Moms Network Linktree,
    #     "Spread the Joy" statue map, Palmetto Parents (URL unconfirmed)
    #   Removed (websites don't exist): Charleston with Kids, Littles in the Lowcountry, CHS for Less
]

DAYS_AHEAD = 90          # how far ahead to keep events (about 3 months)
REQUEST_TIMEOUT = 25
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
