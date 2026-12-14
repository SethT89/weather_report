"""The word bank for Sofia's weather report. Add your own lines to any list!

{name}, {weekday}, {morning}, {high} and {wind} get filled in automatically.
One line is picked from each list. The pick is the same all day (it's based on the date),
so rebuilding a card doesn't change its words.
"""
import random

OPENERS_WEEKDAY = [
    "Gooood morning, weather fans!",
    "Breaking weather news!",
    "Good morning, everybody!",
    "Weather alert from the {name} Weather Center!",
]
OPENERS_WEEKEND = [
    "Happy {weekday}, weather fans!",
    "It's the weekend, weather fans!",
    "Happy {weekday}, everybody!",
]
INTROS = [
    "This is {name} with your forecast!",
    "{name} here with the weather!",
    "It's {name} with your weather report!",
]
SKY = {
    "clear": ["The sun is the boss today, with zero rain clouds in sight.",
              "Sunshine all day long!",
              "Blue skies and sunshine today!"],
    "partly": ["We'll get some sun and some clouds today.",
               "The sun and the clouds are taking turns today."],
    "cloudy": ["Clouds are covering the sky today.",
               "It's a gray and cloudy day."],
    "fog": ["It's foggy out there, so look carefully!"],
    "drizzle": ["Expect a little drizzle today."],
    "rain": ["Grab your umbrella, it's a puddle day!",
             "Rain is on the way, so get ready to splash!"],
    "ice": ["Watch out, it could get icy!"],
    "snow": ["Snowflakes are on the way!",
             "Get ready for snow!"],
    "storm": ["Thunderstorms are rolling in, so listen for the rumble!"],
}
# Rain or snow at one of the times of day. {when} becomes "this morning", "this afternoon", ...
COMING = {
    "rain": ["Rain is coming {when}, so bring your rain jacket!",
             "Get ready to splash, rain is coming {when}!"],
    "drizzle": ["A little drizzle is coming {when}."],
    "snow": ["Snow is coming {when}!", "Get ready for snowflakes {when}!"],
    "ice": ["It could get icy {when}, so walk carefully!"],
    "storm": ["Storms are coming {when}, so listen for thunder!"],
}
MAYBE = {
    "rain": ["There's a small chance of rain {when}."],
    "drizzle": ["There's a small chance of drizzle {when}."],
    "snow": ["There's a small chance of snowflakes {when}."],
    "ice": ["There's a small chance of ice {when}, so be careful."],
    "storm": ["There's a small chance of a storm {when}."],
}
# Rain or snow only very early, before she's out the door
EARLY = {
    "snow": ["There might be a few snowflakes early, but then they stop!"],
    "default": ["There might be a few sprinkles early, but then it dries out!"],
}
WINDY = ["Hold on to your hat, it's a breezy one, with wind up to {wind} miles per hour!",
         "It's a windy one, with gusts up to {wind} miles per hour!"]
SIGN_OFFS = ["Back to you!", "That's the weather, see ya!", "Have a great day!"]


def feel(temp):
    if temp < 35:
        return "freezing cold"
    if temp < 50:
        return "brrr-chilly"
    if temp < 65:
        return "cool"
    if temp < 80:
        return "toasty"
    return "hot"


def report(day, card):
    import rules
    pick = random.Random(day.date.isoformat()).choice
    fill = {"name": card["name"], "weekday": day.date.strftime("%A"), "morning": day.morning,
            "high": day.high, "wind": day.wind}
    lines = [pick(OPENERS_WEEKEND if day.weekend else OPENERS_WEEKDAY), pick(INTROS)]

    likely = day.events(include_optional=False, level="likely")
    possible = day.events(include_optional=False)
    if likely:
        top = day.headline
        lines.append(pick(COMING[top.kind]).replace("{when}", rules.WHEN[top.name]))
    elif possible:
        top = day.headline
        lines.append(pick([x for x in SKY[day.sky] if "zero rain" not in x]))
        lines.append(pick(MAYBE[top.kind]).replace("{when}", rules.WHEN[top.name]))
    elif day.early.possible:
        lines.append(pick(EARLY.get(day.early.kind, EARLY["default"])))
    else:
        lines.append(pick(SKY[day.sky]))

    if day.high - day.morning >= 10:
        if feel(day.high) == feel(day.morning):
            lines.append(f"We start out {feel(day.morning)} at {day.morning} degrees "
                         f"and climb all the way to {day.high} this afternoon.")
        else:
            lines.append(f"We start out {feel(day.morning)} at {day.morning} degrees "
                         f"and warm up to a {feel(day.high)} {day.high} this afternoon.")
    elif day.high - day.morning <= 2:
        lines.append(f"It's {feel(day.morning)} today, around {day.high} degrees all day.")
    else:
        lines.append(f"It's {feel(day.morning)} today, around {day.morning} to {day.high} degrees.")

    note = day.feels_note
    if note and note[0] == "cold":
        if day.wind >= 10:
            lines.append(f"But the wind makes it feel like {note[2]} degrees!")
        else:
            lines.append(f"But it will feel like {note[2]} degrees!")
    elif note:
        lines.append(f"But the sticky air makes it feel like {note[2]} degrees!")

    if day.wind >= 15:
        lines.append(pick(WINDY))

    outer = card["outer"]
    if outer and day.layers and not likely:
        lines.append(f"{outer['label']} in the morning, off by lunch.")
    else:
        label = card["outfit"][0]["label"]
        if label[1:2] != "-":                    # keep "T-shirt" as is
            label = label[0].lower() + label[1:]
        lines.append(f"Don't forget your {label}!")

    lines.append(pick(SIGN_OFFS))
    return " ".join(lines).format(**fill)
