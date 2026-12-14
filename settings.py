"""Things you might want to change. Everything else reads from here."""

NAME = "Sofia"

# Arlington, TX 76013
LATITUDE = 32.72
LONGITUDE = -97.14
TIMEZONE = "America/Chicago"

# After this hour (local time), the card is built for tomorrow instead of today.
TOMORROW_AFTER_HOUR = 15

# Timeline style: "sun" = Sunrise / Midday / Sunset
#                 "my day" = Morning / Lunch / Afternoon
TIMELINE_STYLE = "sun"

# ---------------------------------------------------------------------------------------
# Times of day that matter for clothes. The outfit, rain/snow gear and tips only look at
# these. (name, start, end) as "H:MM" in 24-hour time. Rain/snow before the first one
# counts as "early". "evening" is optional: it only adds a tip, never changes the outfit.
WEEKDAY_TIMES = [
    ("morning", "7:30", "8:15"),
    ("lunch", "11:15", "12:00"),
    ("afternoon", "15:30", "16:00"),
    ("evening", "16:00", "18:00"),
]
# Weekends and days off
DAY_OFF_TIMES = [
    ("morning", "8:00", "11:00"),
    ("lunch", "11:00", "14:00"),
    ("afternoon", "14:00", "18:00"),
]

# Arlington ISD 2026-27 (elementary). First and last day, then days with no school.
# Check against the official calendar at aisd.net once a year.
SCHOOL_YEAR = ("2026-08-12", "2027-05-26")
NO_SCHOOL = [
    "2026-09-07",                      # Labor Day
    "2026-09-08",                      # Student holiday
    "2026-10-09",                      # Student holiday / parent conferences
    "2026-11-02", "2026-11-03",        # Student holidays
    ("2026-11-23", "2026-11-27"),      # Thanksgiving break
    ("2026-12-21", "2027-01-05"),      # Winter break + student holidays
    "2027-01-18",                      # MLK Day
    "2027-02-12",                      # Student holiday / parent conferences
    "2027-02-15", "2027-02-16",        # Student holidays
    ("2027-03-15", "2027-03-19"),      # Spring break
    "2027-03-26",                      # Student holiday (bad-weather make-up day if needed)
    "2027-04-23",                      # Student holiday (bad-weather make-up day if needed)
]

# ---------------------------------------------------------------------------------------
# Rain and snow: how sure does the forecast have to be?
LIKELY = 50            # chance at/above this during a moment: plan for it (gear, banner)
POSSIBLE = 20          # chance at/above this: mention it with its timing; below: ignore
SNOW_DAY_INCHES = 0.5  # snow during the day (or on the ground in the morning) for "Snow day!"

# Outfit rule thresholds (degrees F, mph). "Morning" = the first time of day above.
FREEZING = 35          # morning below this: warm coat, hat, gloves
COAT = 50              # morning below this: coat
HOODIE = 65            # morning below this: hoodie
SHORT_SLEEVES = 75     # later in the day at/above this: T-shirt, no extra layer needed
SHORTS = 80            # later in the day at/above this (and a mild morning): shorts
LAYERS_SWING = 15      # later this much warmer than morning: "take it off by lunch"
WIND_CARD = 15         # wind at/above this: Wind earns a fact card, banner says breezy
HOT = 90               # high (or feels-like) at/above this: "drink water" tip
FEELS_LIKE_GAP = 8     # say "feels like" when it's this many degrees off the real temperature

# Cloudflare (not secret; the API token is a GitHub secret)
CLOUDFLARE_ACCOUNT_ID = "289ae84267f635a1d9b038f5fa3fc75d"
KV_NAMESPACE_ID = "950165309b254d0abf6fece5150b618e"

# A scheduled run skips building if a card for the same day was built this recently
# (so the 6:00 AM backup doesn't redo a good 5:30 AM card).
SKIP_IF_BUILT_WITHIN_MINUTES = 90
