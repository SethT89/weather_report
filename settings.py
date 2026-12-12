"""Things you might want to change. Everything else reads from here."""

NAME = "Sofia"

# Arlington, TX 76013
LATITUDE = 32.72
LONGITUDE = -97.14
TIMEZONE = "America/Chicago"

# After this hour (local time), the card is built for tomorrow instead of today.
TOMORROW_AFTER_HOUR = 15

# Timeline style: "sun" = Sunrise / Midday / Sunset
#                 "my day" = Morning / Recess / After school (weekends: Morning / Lunch / Afternoon)
TIMELINE_STYLE = "sun"

# Outfit rule thresholds (degrees F, percent, mph)
FREEZING = 35          # morning below this: warm coat, hat, gloves
COAT = 50              # morning below this: coat
HOODIE = 65            # morning below this: hoodie
SHORT_SLEEVES = 75     # afternoon at/above this: T-shirt, no extra layer needed
SHORTS = 80            # afternoon at/above this (and a mild morning): shorts
LAYERS_SWING = 15      # afternoon this much warmer than morning: "take it off at recess"
RAIN_GEAR = 40         # rain chance at/above this: rain jacket + boots
RAIN_CARD = 20         # rain chance at/above this: Rain earns a fact card
WIND_CARD = 15         # wind at/above this: Wind earns a fact card, banner says breezy
HOT = 90               # high at/above this: "drink water" tip

# Cloudflare (not secret; the API token is a GitHub secret)
CLOUDFLARE_ACCOUNT_ID = "289ae84267f635a1d9b038f5fa3fc75d"
KV_NAMESPACE_ID = "950165309b254d0abf6fece5150b618e"

# A scheduled run skips building if a card for the same day was built this recently
# (so the 6:00 AM backup doesn't redo a good 5:30 AM card).
SKIP_IF_BUILT_WITHIN_MINUTES = 90
