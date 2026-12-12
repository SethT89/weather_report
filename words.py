"""The word bank for Sofia's weather report. Add your own lines to any list!

{name}, {weekday}, {morning}, {high}, {wind} and {rain} get filled in automatically.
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
RAIN_LATER = ["There's a good chance of rain later, so be ready!"]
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
    pick = random.Random(day.date.isoformat()).choice
    fill = {"name": card["name"], "weekday": day.date.strftime("%A"), "morning": day.morning,
            "high": day.high, "wind": day.wind, "rain": day.rain}
    lines = [pick(OPENERS_WEEKEND if day.weekend else OPENERS_WEEKDAY), pick(INTROS)]

    sky = pick(SKY[day.kind])
    if day.rain >= 40 and day.kind in ("clear", "partly", "cloudy", "fog"):
        sky = sky.replace(", with zero rain clouds in sight", "") + " " + pick(RAIN_LATER)
    lines.append(sky)

    if day.high - day.morning >= 10:
        if feel(day.high) == feel(day.morning):
            lines.append(f"We start out {feel(day.morning)} at {day.morning} degrees "
                         f"and climb all the way to {day.high} this afternoon.")
        else:
            lines.append(f"We start out {feel(day.morning)} at {day.morning} degrees "
                         f"and warm up to a {feel(day.high)} {day.high} this afternoon.")
    else:
        lines.append(f"It's {feel(day.morning)} today, around {day.morning} to {day.high} degrees.")

    if day.wind >= 15:
        lines.append(pick(WINDY))

    outer = card["outer"]
    if outer and day.high - day.morning >= 15:
        when = "by lunch" if day.weekend else "by recess"
        lines.append(f"{outer['label']} in the morning, off {when}.")
    else:
        label = card["outfit"][0]["label"]
        if label[1:2] != "-":                    # keep "T-shirt" as is
            label = label[0].lower() + label[1:]
        lines.append(f"Don't forget your {label}!")

    lines.append(pick(SIGN_OFFS))
    return " ".join(lines).format(**fill)
