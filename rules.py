"""Turns a forecast into everything the card shows (except the weather report script).

Rain and snow are judged hour by hour, and only during the times of day that matter
(morning, lunch, afternoon, evening; set in settings.py). A shower at 3 AM doesn't make
it a rainy day.
"""
from datetime import date, datetime, timedelta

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
SKY_WORD = {"clear": "Sunny", "partly": "Partly cloudy", "cloudy": "Cloudy", "fog": "Foggy"}
KIND_ICON = {"clear": "sun", "partly": "sun", "cloudy": "cloud", "fog": "cloud-fog",
             "drizzle": "cloud-rain", "ice": "temperature-minus", "rain": "cloud-rain",
             "snow": "cloud-snow", "storm": "cloud-storm"}
WET = ("storm", "ice", "snow", "rain", "drizzle")      # most serious first
NOUN = {"storm": "storms", "ice": "ice", "snow": "snow", "rain": "rain", "drizzle": "drizzle"}
LABEL = {"storm": "Storms", "ice": "Ice", "snow": "Snow", "rain": "Rain", "drizzle": "Rain"}

# How each moment is said on the card
WHEN = {"early": "early", "morning": "this morning", "lunch": "around lunch",
        "afternoon": "this afternoon", "evening": "this evening"}
SHORT_WHEN = {"early": "early", "morning": "in the morning", "lunch": "at lunch",
              "afternoon": "in the afternoon", "evening": "this evening"}
OPTIONAL = "evening"        # only adds a tip; never changes the outfit


def weather_kind(code):
    for kind, codes in KINDS.items():
        if code in codes:
            return kind
    return "cloudy"


def _clock(text):
    hour, minute = text.split(":")
    return int(hour), int(minute)


def is_school_day(day):
    if day.weekday() >= 5:
        return False
    first, last = (date.fromisoformat(d) for d in S.SCHOOL_YEAR)
    if not first <= day <= last:
        return False
    for entry in S.NO_SCHOOL:
        start, end = (entry, entry) if isinstance(entry, str) else entry
        if date.fromisoformat(start) <= day <= date.fromisoformat(end):
            return False
    return True


class Moment:
    """One stretch of time (e.g. lunch): its temperature and any rain or snow."""

    def __init__(self, day, name, start, end):
        self.name = name
        self.start, self.end = start, end
        hours = day.hours_between(start, end)
        self.temp = round((day.temp_at(start) + day.temp_at(end)) / 2)
        self.feels = round((day.feels_at(start) + day.feels_at(end)) / 2)
        self.chance = max((h["chance"] for h in hours), default=0)
        self.snow = sum(h["snow"] for h in hours)
        kinds = [h["kind"] for h in hours if h["chance"] >= S.POSSIBLE and h["kind"] in WET]
        if not kinds and self.chance >= S.POSSIBLE:
            # Chance of rain/snow but no wet weather code: go by temperature
            kinds = ["snow" if self.temp <= 33 else "rain"]
        self.kind = min(kinds, key=WET.index) if kinds else None

    @property
    def likely(self):
        return self.kind is not None and self.chance >= S.LIKELY

    @property
    def possible(self):
        return self.kind is not None and self.chance >= S.POSSIBLE


class Day:
    """One day of forecast, seen through the times of day that matter."""

    def __init__(self, forecast, day):
        self.date = day
        self.school = is_school_day(day)
        self.weekend = not self.school           # wording for days off
        daily = forecast["daily"]
        i = daily["time"].index(day.isoformat())
        self.high = round(daily["temperature_2m_max"][i])
        self.low = round(daily["temperature_2m_min"][i])
        self.wind = round(daily["wind_speed_10m_max"][i] or 0)
        self.sunrise = datetime.fromisoformat(daily["sunrise"][i])
        self.sunset = datetime.fromisoformat(daily["sunset"][i])

        hourly = forecast["hourly"]
        n = len(hourly["time"])
        def column(name, default=0):
            return hourly.get(name) or [default] * n
        self.hourly = {}
        feels = hourly.get("apparent_temperature") or hourly["temperature_2m"]
        for t, temp, fl, chance, code, snow in zip(hourly["time"], hourly["temperature_2m"], feels,
                                                   column("precipitation_probability"),
                                                   column("weather_code", 3), column("snowfall")):
            self.hourly[datetime.fromisoformat(t)] = {
                "temp": temp, "feels": temp if fl is None else fl, "chance": chance or 0,
                "code": code, "kind": weather_kind(code), "snow": snow or 0}

        plan = S.WEEKDAY_TIMES if self.school else S.DAY_OFF_TIMES
        self.moments = [Moment(self, name, self.at(*_clock(a)), self.at(*_clock(b)))
                        for name, a, b in plan]
        self.early = Moment(self, "early", self.at(0), self.moments[0].start)

    # ---- time helpers ----
    def at(self, hour, minute=0):
        return datetime(self.date.year, self.date.month, self.date.day, hour, minute)

    def hours_between(self, start, end):
        """The forecast hours that overlap start..end."""
        t = start.replace(minute=0)
        result = []
        while t < end:
            if t in self.hourly:
                result.append(self.hourly[t])
            t += timedelta(hours=1)
        return result

    def _blend(self, when, key):
        before = when.replace(minute=0, second=0, microsecond=0)
        t0 = self.hourly[before][key]
        t1 = self.hourly.get(before + timedelta(hours=1), {key: t0})[key]
        frac = (when - before).total_seconds() / 3600
        return round(t0 + (t1 - t0) * frac)

    def temp_at(self, when):
        """Temperature at any time, blended between the two nearest hours."""
        return self._blend(when, "temp")

    def feels_at(self, when):
        """Feels-like temperature (wind chill / heat index) at any time."""
        return self._blend(when, "feels")

    # ---- what the day is like ----
    @property
    def main_moments(self):
        """The times that decide what she wears and brings (not the optional evening)."""
        return [m for m in self.moments if m.name != OPTIONAL]

    @property
    def morning(self):
        return self.moments[0].temp

    @property
    def dress(self):
        """Temperature to dress for in the morning: the real one or the feels-like, whichever is colder."""
        return min(self.morning, self.moments[0].feels)

    @property
    def feels_high(self):
        """Hottest feels-like temperature while she's out (not the optional evening)."""
        hours = self.hours_between(self.moments[0].start, self.main_moments[-1].end)
        return round(max((h["feels"] for h in hours), default=self.high))

    @property
    def feels_note(self):
        """('cold', real, feels) or ('hot', real, feels) when it's FEELS_LIKE_GAP+ off; else None."""
        first = self.moments[0]
        if first.temp - first.feels >= S.FEELS_LIKE_GAP:
            return "cold", first.temp, first.feels
        if self.feels_high - self.high >= S.FEELS_LIKE_GAP:
            return "hot", self.high, self.feels_high
        return None

    @property
    def hot(self):
        return self.high >= S.HOT or self.feels_high >= S.HOT

    @property
    def later(self):
        """Warmest later moment, counting wind chill (a windy 46° isn't T-shirt weather)."""
        return max(min(m.temp, m.feels) for m in self.main_moments[1:])

    @property
    def swing(self):
        return self.later - self.dress

    @property
    def layers(self):
        """Big warm-up AND warm enough later to actually take the layer off."""
        return self.swing >= S.LAYERS_SWING and self.later >= S.COAT

    @property
    def sky(self):
        """Most common sky during daylight (8 AM-5 PM), ignoring rain/snow hours."""
        counts = {}
        for h in self.hours_between(self.at(8), self.at(17)):
            kind = h["kind"] if h["kind"] in SKY_WORD else "cloudy"
            counts[kind] = counts.get(kind, 0) + 1
        return max(counts, key=counts.get) if counts else "cloudy"

    @property
    def snow_on_ground(self):
        return self.early.snow >= S.SNOW_DAY_INCHES and self.morning <= 34

    @property
    def daytime_snow(self):
        """Snow (inches) from her first moment to her last."""
        return sum(h["snow"] for h in self.hours_between(self.moments[0].start,
                                                          self.moments[-1].end))

    def events(self, include_optional=True, level="possible"):
        """Moments with rain/snow, in time order."""
        moments = self.moments if include_optional else self.main_moments
        return [m for m in moments if getattr(m, level)]

    @property
    def headline(self):
        """The single most important rain/snow moment (likely beats possible)."""
        wet = self.events(include_optional=False)
        if not wet:
            return None
        return max(wet, key=lambda m: (m.likely, -WET.index(m.kind), m.chance))

    @property
    def kind(self):
        """Overall kind of day, for the big icon."""
        likely = self.events(include_optional=False, level="likely")
        if likely:
            return min((m.kind for m in likely), key=WET.index)
        if self.snow_on_ground:
            return "snow"
        return self.sky


def clock(when):
    return when.strftime("%I:%M %p").lstrip("0")


def timeline(day):
    if S.TIMELINE_STYLE == "my day":
        if day.weekend:
            points = [("weather/sunrise", "Morning", day.at(8)), ("weather/sun", "Lunch", day.at(12)),
                      ("weather/sunset", "Afternoon", day.at(15))]
        else:
            points = [("weather/sunrise", "Morning", day.at(7, 30)), ("weather/sun", "Lunch", day.at(12)),
                      ("weather/sunset", "Afternoon", day.at(15, 30))]
    else:
        mid_icon = "weather/" + ("sun" if day.sky in ("clear", "partly") else KIND_ICON[day.sky])
        points = [("weather/sunrise", "Sunrise", day.sunrise), (mid_icon, "Midday", day.at(12)),
                  ("weather/sunset", "Sunset", day.sunset)]
    result = []
    for icon, label, when in points:
        temp, feels = day.temp_at(when), day.feels_at(when)
        result.append({"icon": icon, "label": label, "time": clock(when), "temp": temp,
                       "feels": feels if abs(feels - temp) >= S.FEELS_LIKE_GAP else None})
    return result


def banner(day):
    """Returns (text, alert). Big days get a black 'alert' banner."""
    likely = day.events(include_optional=False, level="likely")
    kinds = {m.kind for m in likely}
    if "ice" in kinds:
        return "Icy day! Careful steps!", True
    if "storm" in kinds:
        return "Stormy day! Listen for thunder!", True
    if day.snow_on_ground or ("snow" in kinds and day.daytime_snow >= S.SNOW_DAY_INCHES):
        return "Snow day! Boots and gloves!", True

    sky = SKY_WORD[day.sky]
    if likely:
        top = day.headline
        if len(likely) >= 2:
            return {"snow": "Snowy day", "drizzle": "Drizzly day"}.get(top.kind, "Rainy day"), False
        return f"{LABEL[top.kind]} {WHEN[top.name]}", False
    if day.events(include_optional=False):
        return f"{sky}, chance of {NOUN[day.headline.kind]}", False
    if day.early.possible:
        noun = "Flurries" if day.early.kind == "snow" else "Showers"
        return f"{noun} early, then {sky.lower()}", False

    if day.wind >= S.WIND_CARD:
        return sky + " and breezy", False
    if day.hot:
        return sky + " and hot", False
    if day.layers:
        return sky + " and warming up", False
    if day.high < 50:
        return sky + " and chilly", False
    return sky + " today", False


def facts(day):
    """Left column: High over Low (always). Right column: the two most important things today."""
    left = [{"icon": "weather/arrow-up", "label": "High", "value": f"{day.high}°"},
            {"icon": "weather/arrow-down", "label": "Low", "value": f"{day.low}°"}]
    candidates = []
    if day.daytime_snow >= 0.1 and any(m.kind == "snow" for m in day.events(level="likely")):
        candidates.append({"icon": "weather/snowflake", "label": "Snow",
                           "value": f"{day.daytime_snow:.1f} in"})

    event = day.headline or (day.events()[0] if day.events() else None) \
        or (day.early if day.early.possible else None)
    if event:
        icon = {"snow": "snowflake", "ice": "temperature-minus", "storm": "cloud-storm"}.get(
            event.kind, "umbrella")
        candidates.append({"icon": "weather/" + icon,
                           "label": f"{LABEL[event.kind]} {SHORT_WHEN[event.name]}",
                           "value": f"{event.chance}%"})
    else:
        top = max(m.chance for m in day.moments)
        candidates.append({"icon": "weather/umbrella", "label": "Rain", "value": f"{top}%"})

    wind = {"icon": "weather/wind", "label": "Wind", "value": f"{day.wind} mph"}
    if day.wind >= S.WIND_CARD:
        candidates.insert(0, wind)
    elif len(candidates) < 2:
        candidates.append(wind)
    return [left, candidates[:2]]


def outfit(day):
    """Returns (list of items, the outer layer item or None).
    She wears what the morning needs; things only needed later are packed."""
    m, later = day.dress, day.later
    worn_moments = day.main_moments[:2]                 # morning + lunch
    wet_now = [x for x in worn_moments if x.likely and x.kind in ("rain", "drizzle", "storm")]
    snowy = day.snow_on_ground or any(x.likely and x.kind in ("snow", "ice") for x in worn_moments)

    items = []
    outer = None
    if m < S.FREEZING:
        outer = {"icon": "heavy-coat", "label": "Warm coat"}
    elif m < S.COAT:
        outer = {"icon": "coat", "label": "Coat"}
    elif m < S.HOODIE:
        outer = {"icon": "hoodie", "label": "Hoodie"}
    if wet_now and (outer is None or outer["icon"] == "hoodie"):
        outer = {"icon": "rain-jacket", "label": "Rain jacket"}
    if outer:
        items.append(outer)

    if later >= S.SHORT_SLEEVES or (outer and later >= S.HOODIE):
        items.append({"icon": "tshirt", "label": "T-shirt"})
    else:
        items.append({"icon": "long-sleeves", "label": "Long sleeves"})

    if later >= S.SHORTS and m >= S.HOODIE - 5 and not wet_now:
        items.append({"icon": "shorts", "label": "Shorts"})
    else:
        items.append({"icon": "pants", "label": "Pants"})

    if wet_now or snowy:
        items.append({"icon": "rain-boots", "label": "Boots" if snowy else "Rain boots"})
    if m < S.FREEZING or snowy:
        items.append({"icon": "hat", "label": "Hat"})
        items.append({"icon": "gloves", "label": "Gloves"})
    if len(items) > 5:                      # too many: pants are a given in the cold
        items = [i for i in items if i["icon"] != "pants"]
    return items[:5], outer


def tip(day, outer, items):
    likely = day.events(include_optional=False, level="likely")
    kinds = {x.kind for x in likely}
    if "ice" in kinds:
        return "Walk slowly, it might be slippery!"
    if day.snow_on_ground or "snow" in kinds:
        return "Snow! Boots, hat and gloves on!"
    if "storm" in kinds:
        return "Hear thunder? Head inside!"
    wearing_rain_gear = any(i["icon"] == "rain-jacket" for i in items)
    if likely and wearing_rain_gear:
        return "Keep your rain jacket handy!"
    if likely:                               # rain only later in the day
        return "Pack your rain jacket for later!"
    if outer and day.layers:
        top = items[1]["label"] if len(items) > 1 else "T-shirt"
        if top[1:2] != "-":                      # keep "T-shirt" as is
            top = top.lower()
        return f"{outer['label']} for the morning, {top} by lunch!"
    note = day.feels_note
    if note and note[0] == "cold" and outer:
        cause = " with the wind" if day.wind >= 10 else ""
        return f"Feels like {note[2]}°{cause}! Zip up your {outer['label'].lower()}!"
    if day.dress < S.FREEZING:
        return "Bundle up, it's freezing out!"
    if note and note[0] == "hot":
        return f"Feels like {note[2]}°! Drink lots of water."
    if day.hot:
        return "It's hot! Drink lots of water."
    if day.events(include_optional=False):
        return f"Small chance of {NOUN[day.headline.kind]}, so check the sky!"
    if outer and outer["icon"] in ("coat", "heavy-coat"):
        if day.wind >= S.WIND_CARD:
            return f"Windy and chilly! Zip up your {outer['label'].lower()}!"
        return f"Chilly day! Keep your {outer['label'].lower()} on."
    return "Comfy clothes kind of day!"


def evening_tip(day):
    """One line about playing outside in the evening (only on days that list an evening)."""
    evening = next((m for m in day.moments if m.name == OPTIONAL), None)
    if evening is None:
        return None
    if evening.possible:
        return f"Playing outside later? It might be {'snowy' if evening.kind == 'snow' else 'wet'}."
    if max(evening.temp, evening.feels) >= S.HOT:
        return "Playing outside later? It's hot, bring water!"
    if min(evening.temp, evening.feels) < 45:
        return "Playing outside later? Bring your coat!"
    if day.sky in ("clear", "partly") and 55 <= evening.temp < 85:
        return "Great weather for playing outside later!"
    return None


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
        "evening": evening_tip(day),
    }


def explain(day):
    """A plain-text summary of the moments, for the build log."""
    lines = [f"{'Weekday' if day.school else 'Day off'}: "
             f"sky {day.sky}, high {day.high}, wind {day.wind}"]
    for m in [day.early] + day.moments:
        wet = f"{m.kind} {m.chance}%" if m.kind else f"dry ({m.chance}%)"
        snow = f", snow {m.snow:.1f} in" if m.snow else ""
        lines.append(f"  {m.name:<10} {m.start:%H:%M}-{m.end:%H:%M}  {m.temp:>3}° "
                     f"(feels {m.feels:>3}°)  {wet}{snow}")
    return "\n".join(lines)
