"""Settings for the all-around events page (docs/all/).

Same sources as the family page, scored differently: food & drink, markets and
outdoors/fitness first; the whole Charleston area; all-ages events only.
Anything not set here comes from config.py.
"""
from config import *  # noqa: F401,F403 — start from the family settings, then override

SITE_TITLE = "Charleston Events"
SITE_TAGLINE = "Food, markets, outdoors & more around Charleston · all ages"
PAGE_PATH = "all"            # published at …/chs-family-events/all/
NAV_LABEL = "Everything"

# No kids' age window. Events clearly meant only for young children rank lower.
KID_MIN_AGE = None
KID_MAX_AGE = None
KIDS_ONLY_MAX_AGE = 12        # an event "for ages 3–8" counts as kids-only
KIDS_ONLY_MULTIPLIER = 0.5
SKIP_AUDIENCES = []           # keep library programs for teens and adults
KIDS_ONLY_AUDIENCES = ["Children", "Kids", "Babies", "Toddlers", "Tweens", "Preschool"]
# Titles or descriptions that mark an event as mainly for children.
KIDS_ONLY_KEYWORDS = ["kids", "kid's", "children", "children's", "child", "toddler", "toddlers",
                      "preschool", "storytime", "story time", "tots", "little ones", "santa",
                      "mrs. claus", "elf", "teens", "tweens", "homeschool", "lego", "pokémon",
                      "pokemon", "for families"]
# Venue names like "Folly Beach" or "County Park" shouldn't decide the category here.
CATEGORIZE_ON_VENUE = False

CATEGORIES = {
    "Trivia & games": {
        "weight": 1.0,
        "keywords": ["trivia", "music trivia", "pub quiz", "quiz night", "bingo", "music bingo",
                     "drag bingo", "game night", "games night", "name that tune", "jeopardy",
                     "family feud", "the office trivia", "friends trivia", "disney trivia"],
    },
    "Happy hours & nightlife": {
        "weight": 1.0,
        "keywords": ["happy hour", "happy hours", "half-price", "half price", "drink specials",
                     "oyster happy hour", "$1 oysters", "wine down",
                     "karaoke", "tap takeover", "rooftop", "oyster roast",
                     "industry night", "ladies night", "date night", "after work"],
    },
    "Food & drink": {
        "weight": 1.0,
        "keywords": ["food", "foodie", "restaurant", "chef", "dinner", "brunch", "lunch", "breakfast",
                     "oyster", "oyster roast", "shrimp", "bbq", "barbecue", "taco", "pizza",
                     "food truck", "pop-up", "popup", "bakery", "coffee", "tea", "donut",
                     "cookie", "chocolate", "cooking class", "supper", "feast", "fish fry",
                     "low country boil", "lowcountry boil", "brewery", "winery", "cider"],
    },
    "Markets & shopping": {
        "weight": 1.0,
        "keywords": ["market", "farmers market", "holiday market", "night market", "flea",
                     "vintage", "thrift", "makers", "artisan", "craft fair", "craft show",
                     "bazaar", "boutique", "pop-up shop", "trunk show", "sidewalk sale",
                     "shop small", "maker"],
    },
    "Outdoors & fitness": {
        "weight": 1.0,
        "keywords": ["run", "5k", "10k", "half marathon", "race", "fun run", "yoga", "pilates",
                     "barre", "boot camp", "bootcamp", "fitness", "workout", "paddle",
                     "paddleboard", "kayak", "canoe", "hike", "walk", "bike", "cycling",
                     "beach", "park", "garden", "nature", "birding", "bird walk", "sunrise",
                     "sunset", "cleanup", "clean-up", "sweep", "plant", "trail", "fishing",
                     "boat", "cruise", "pickleball", "tennis", "golf"],
    },
    "Festivals & holidays": {
        "weight": 0.85,
        "keywords": ["festival", "fest", "parade", "fair", "fireworks", "tree lighting",
                     "festival of lights", "holiday lights", "block party", "christmas",
                     "holiday", "hanukkah", "menorah", "new year", "celebration"],
    },
    "Music & shows": {
        "weight": 0.7,
        "keywords": ["live music", "concert", "band", "symphony", "orchestra", "jazz",
                     "bluegrass", "open mic", "theatre", "theater", "musical", "ballet",
                     "comedy", "improv", "film", "movie", "screening", "performance"],
    },
    "Arts & learning": {
        "weight": 0.7,
        "keywords": ["art", "gallery", "exhibit", "exhibition", "museum", "history", "tour",
                     "lecture", "talk", "book signing", "author", "workshop", "class",
                     "painting", "pottery", "photography", "plantation"],
    },
}

KID_FRIENDLY_KEYWORDS = []    # no catch-all "family" category on this page

EXCLUDED_KEYWORDS = [
    # adults-only (you chose all-ages)
    "21+", "21 and over", "18+", "adults only", "adult only", "bar crawl", "pub crawl",
    "wine tasting", "beer tasting", "bourbon tasting", "whiskey tasting",
    "burlesque", "speed dating", "singles", "haunted house",
    # government calendars
    "city council", "town council", "committee", "commission", "board of zoning",
    "zoning appeals", "public hearing", "planning commission", "agenda", "office hours",
    "cancelled", "canceled", "garbage", "recycling collection", "city offices closed",
]

MAX_DRIVE_MINUTES = 60        # anywhere in the Charleston area


def drive_multiplier(minutes: int) -> float:
    """Distance matters only a little on this page."""
    if minutes <= 25:
        return 1.0
    if minutes <= 40:
        return 0.95
    return 0.9


def day_multiplier(weekday: int, hour) -> float:
    if weekday in (5, 6):
        return 1.0
    if weekday == 4:
        return 1.0 if (hour is None or hour >= 16) else 0.8
    return 0.85 if (hour is None or hour >= 15) else 0.6   # after-work and evenings are fine
