"""Turns a forecast into everything the card shows (except the weather report script)."""
from datetime import datetime, timedelta

import settings as S

# Open-Meteo weather codes (WMO) grouped into kinds of weather
KINDS = {
    "clear": {0, 1},
    "partly": {2},
    "cloudy": {3},
    "fog": {45, 48},
    "drizzle": {51, 53, 55},
    "ice": {56, 57, 66, 67},
    "rain": {61, 63, 65, 80, 81, 82},
    "snow": {71, 73, 75, 77, 85, 86},
    "storm": {95, 96, 99},
}
KIND_WORD = {"clear": "Sunny", "partly": "Partly cloudy", "cloudy": "Cloudy", "fog": "Foggy",
             "drizzle": "Drizzly", "ice": "Icy", "rain": "Rainy", "snow": "Snowy", "storm": "Stormy"}
KIND_ICON = {"clear": "sun", "partly": "sun", "cloudy": "cloud", "fog": "cloud-fog",
             "drizzle": "cloud-rain", "ice": "temperature-minus", "rain": "cloud-rain",
             "snow": "cloud-snow", "storm": "cloud-storm"}
WET_KINDS = {"drizzle", "rain", "storm"}


def weather_kind(code):
    for kind, codes in KINDS.items():
        if code in codes:
            return kind
    return "cloudy"


class Day:
    """One day of forecast, with helpers to read temperatures at any time."""

    def __init__(self, forecast, day):
        self.date = day
        daily = forecast["daily"]
        i = daily["time"].index(day.isoformat())
        self.code = daily["weather_code"][i]
        self.kind = weather_kind(self.code)
        self.high = round(daily["temperature_2m_max"][i])
        self.low = round(daily["temperature_2m_min"][i])
        self.rain = round(daily["precipitation_probability_max"][i] or 0)
        self.wind = round(daily["wind_speed_10m_max"][i] or 0)
        self.snow = daily.get("snowfall_sum", [0] * (i + 1))[i] or 0          # inches
        self.sunrise = datetime.fromisoformat(daily["sunrise"][i])
        self.sunset = datetime.fromisoformat(daily["sunset"][i])
        self.hours = {datetime.fromisoformat(t): temp for t, temp in
                      zip(forecast["hourly"]["time"], forecast["hourly"]["temperature_2m"])}
        self.weekend = day.weekday() >= 5

    def temp_at(self, when):
        """Temperature at any time, blended between the two nearest hours."""
        before = when.replace(minute=0, second=0, microsecond=0)
        after = before + timedelta(hours=1)
        t0 = self.hours.get(before)
        t1 = self.hours.get(after, t0)
        frac = (when - before).total_seconds() / 3600
        return round(t0 + (t1 - t0) * frac)

    def at(self, hour, minute=0):
        return datetime(self.date.year, self.date.month, self.date.day, hour, minute)

    @property
    def morning(self):
        return self.temp_at(self.at(7, 30))

    @property
    def afternoon(self):
        return max(self.temp_at(self.at(h)) for h in range(12, 18))

    @property
    def swing(self):
        return self.afternoon - self.morning

    @property
    def wet(self):
        return self.kind in WET_KINDS or self.rain >= S.RAIN_GEAR


def clock(when):
    return when.strftime("%I:%M %p").lstrip("0")


def timeline(day):
    if S.TIMELINE_STYLE == "my day":
        if day.weekend:
            points = [("weather/sunrise", "Morning", day.at(8)), ("weather/sun", "Lunch", day.at(12)),
                      ("weather/sunset", "Afternoon", day.at(15))]
        else:
            points = [("weather/sunrise", "Morning", day.at(7, 30)), ("weather/sun", "Recess", day.at(12)),
                      ("weather/sunset", "After school", day.at(15, 30))]
    else:
        mid_icon = "weather/" + ("sun" if day.kind in ("clear", "partly") else KIND_ICON[day.kind])
        points = [("weather/sunrise", "Sunrise", day.sunrise), (mid_icon, "Midday", day.at(12)),
                  ("weather/sunset", "Sunset", day.sunset)]
    result = [{"icon": icon, "label": label, "time": clock(when), "temp": day.temp_at(when)}
              for icon, label, when in points]
    warmest = max(p["temp"] for p in result)
    for p in result:
        p["hot"] = p["temp"] == warmest
    return result


def banner(day):
    """Returns (text, alert). Big days get a black 'alert' banner."""
    if day.kind == "ice":
        return "Icy day! Careful steps!", True
    if day.kind == "snow" or day.snow >= 0.1:
        return "Snow day! Boots and gloves!", True
    if day.kind == "storm":
        return "Stormy day! Listen for thunder!", True
    base = KIND_WORD[day.kind]
    if day.rain >= S.RAIN_GEAR and day.kind not in WET_KINDS:
        return base + ", rain on the way", False
    if day.wind >= S.WIND_CARD:
        return base + " and breezy", False
    if day.high >= S.HOT:
        return base + " and hot", False
    if day.swing >= S.LAYERS_SWING:
        return base + " and warming up", False
    if day.high < 50:
        return base + " and chilly", False
    return base + " today", False


def facts(day):
    """Left column: High over Low (always). Right column: the two most important things today."""
    left = [{"icon": "weather/arrow-up", "label": "High", "value": f"{day.high}°"},
            {"icon": "weather/arrow-down", "label": "Low", "value": f"{day.low}°"}]
    wintry = day.kind in ("snow", "ice") or day.snow >= 0.1
    rain = {"icon": "weather/umbrella", "label": "Snow chance" if wintry else "Rain",
            "value": f"{day.rain}%"}
    wind = {"icon": "weather/wind", "label": "Wind", "value": f"{day.wind} mph"}
    candidates = []
    if day.kind == "ice":
        candidates.append({"icon": "weather/temperature-minus", "label": "Ice", "value": "Careful!"})
    if day.kind == "snow" or day.snow >= 0.1:
        amount = f"{day.snow:.1f} in" if day.snow >= 0.1 else "Flurries"
        candidates.append({"icon": "weather/snowflake", "label": "Snow", "value": amount})
    if day.kind == "storm":
        candidates.append({"icon": "weather/cloud-storm", "label": "Storms", "value": "Likely"})
    if day.rain >= S.RAIN_CARD:
        candidates.append(rain)
    if day.wind >= S.WIND_CARD:
        candidates.append(wind)
    for default in (rain, wind):               # quiet day: fill with rain and wind
        if default not in candidates:
            candidates.append(default)
    return [left, candidates[:2]]


def outfit(day):
    """Returns (list of items, the outer layer item or None)."""
    m, a = day.morning, day.afternoon
    items = []
    outer = None
    if m < S.FREEZING:
        outer = {"icon": "heavy-coat", "label": "Warm coat"}
    elif m < S.COAT:
        outer = {"icon": "coat", "label": "Coat"}
    elif m < S.HOODIE:
        outer = {"icon": "hoodie", "label": "Hoodie"}
    if day.wet and (outer is None or outer["icon"] == "hoodie"):
        outer = {"icon": "rain-jacket", "label": "Rain jacket"}
    if outer:
        items.append(outer)

    if a >= S.SHORT_SLEEVES or (outer and a >= S.HOODIE):
        items.append({"icon": "tshirt", "label": "T-shirt"})
    else:
        items.append({"icon": "long-sleeves", "label": "Long sleeves"})

    if a >= S.SHORTS and m >= S.HOODIE - 5 and not day.wet:
        items.append({"icon": "shorts", "label": "Shorts"})
    else:
        items.append({"icon": "pants", "label": "Pants"})

    snowy = day.kind in ("snow", "ice") or day.snow >= 0.1
    if day.wet or snowy:
        items.append({"icon": "rain-boots", "label": "Boots" if snowy else "Rain boots"})
    if m < S.FREEZING or snowy:
        items.append({"icon": "hat", "label": "Hat"})
        items.append({"icon": "gloves", "label": "Gloves"})
    if len(items) > 5:                      # too many: pants are a given in the cold
        items = [i for i in items if i["icon"] != "pants"]
    return items[:5], outer


def tip(day, outer, items):
    if day.kind == "ice":
        return "Walk slowly, it might be slippery!"
    if day.kind == "snow" or day.snow >= 0.1:
        return "Snow! Boots, hat and gloves on!"
    if day.kind == "storm":
        return "Hear thunder? Head inside!"
    if day.wet:
        if outer and outer["icon"] == "rain-jacket":
            return "Keep your rain jacket handy!"
        return "Bring an umbrella too!"
    if outer and day.swing >= S.LAYERS_SWING:
        name = outer["label"].lower()
        if day.weekend:
            top = items[1]["label"] if len(items) > 1 else "T-shirt"
            return f"{outer['label']} for the morning, {top} by lunch!"
        return f"Take your {name} off at recess!"
    if day.morning < S.FREEZING:
        return "Bundle up, it's freezing out!"
    if day.high >= S.HOT:
        return "It's hot! Drink lots of water."
    return "Comfy clothes kind of day!"


def card(forecast, day_date):
    """Everything the template needs, except the weather report script."""
    day = Day(forecast, day_date)
    items, outer = outfit(day)
    text, alert = banner(day)
    return day, {
        "name": S.NAME,
        "date_label": day_date.strftime("%A, %B ") + str(day_date.day),
        "header_icon": "weather/" + KIND_ICON[day.kind],
        "banner": text,
        "banner_alert": alert,
        "timeline": timeline(day),
        "facts": facts(day),
        "outfit": items,
        "outer": outer,
        "tip": tip(day, outer, items),
    }
