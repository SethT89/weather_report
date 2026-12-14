"""Made-up days to check the rules. Run:  python tests/scenarios.py
Prints what each card would say; add --render to also draw them into out/scenarios/."""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rules  # noqa: E402
import words  # noqa: E402


def make_day(day, temps, chance=None, codes=None, snow=None, wind=10, sunrise="07:24", sunset="17:25",
             feels=None):
    """One day of hourly data (24 values each), plus the next day as filler."""
    chance = chance or [0] * 24
    codes = codes or [1] * 24
    snow = snow or [0] * 24
    nxt = day + timedelta(days=1)
    times = [f"{d}T{h:02d}:00" for d in (day, nxt) for h in range(24)]
    return {
        "hourly": {"time": times, "temperature_2m": temps + temps,
                   "apparent_temperature": (feels or temps) + temps,
                   "precipitation_probability": chance + [0] * 24,
                   "weather_code": codes + [1] * 24, "snowfall": snow + [0] * 24},
        "daily": {"time": [day.isoformat(), nxt.isoformat()],
                  "weather_code": [max(codes), 1], "temperature_2m_max": [max(temps)] * 2,
                  "temperature_2m_min": [min(temps)] * 2, "precipitation_probability_max": [max(chance), 0],
                  "sunrise": [f"{day}T{sunrise}", f"{nxt}T{sunrise}"],
                  "sunset": [f"{day}T{sunset}", f"{nxt}T{sunset}"],
                  "wind_speed_10m_max": [wind, wind], "snowfall_sum": [sum(snow), 0]},
    }


def hours(default, **at):
    """24 values, all `default` except the given hours: hours(0, h5=30, h6=30)."""
    values = [default] * 24
    for key, value in at.items():
        values[int(key[1:])] = value
    return values


COLD_TO_MILD = [31, 30, 30, 29, 29, 29, 30, 31, 33, 37, 42, 46, 50, 53, 55, 56, 55, 52, 48, 45, 42, 40, 38, 36]
MILD = [52, 51, 50, 50, 49, 49, 50, 52, 55, 58, 62, 65, 67, 68, 69, 69, 68, 65, 62, 60, 58, 56, 55, 54]
MON, HOLIDAY = date(2026, 12, 14), date(2026, 12, 21)

SCENARIOS = {
    "flurries_early_then_sunny": make_day(MON, COLD_TO_MILD, chance=hours(0, h3=25, h4=30, h5=30, h6=20),
                                          codes=hours(1, h3=71, h4=71, h5=71, h6=3), snow=hours(0, h4=0.1)),
    "rain_in_the_afternoon": make_day(MON, MILD, chance=hours(5, h15=70, h16=80, h17=60),
                               codes=hours(2, h15=61, h16=63, h17=61)),
    "small_chance_at_lunch": make_day(MON, MILD, chance=hours(5, h11=30, h12=25), codes=hours(3, h11=61)),
    "real_snow_day": make_day(MON, [28] * 24, chance=hours(80), codes=hours(73),
                              snow=hours(0.15, h0=0.2, h1=0.2, h2=0.2)),
    "rainy_morning_holiday": make_day(HOLIDAY, MILD, chance=hours(10, h8=70, h9=80, h10=60),
                                      codes=hours(2, h8=63, h9=63, h10=61)),
    "windy_cold_morning": make_day(MON, COLD_TO_MILD[:7] + [38, 39, 41] + COLD_TO_MILD[10:], wind=18,
                                   feels=[t - 9 for t in COLD_TO_MILD[:7] + [38, 39, 41] + COLD_TO_MILD[10:]]),
    "humid_summer_day": make_day(date(2026, 8, 17), [76, 75, 75, 74, 74, 75, 77, 79, 82, 84, 86, 87,
                                                     88, 88, 89, 88, 87, 85, 83, 81, 80, 79, 78, 77],
                                 feels=[78, 77, 77, 76, 76, 77, 80, 83, 87, 90, 93, 95,
                                        97, 98, 98, 97, 95, 92, 89, 86, 84, 83, 81, 79]),
}

if __name__ == "__main__":
    out = Path("out/scenarios")
    out.mkdir(parents=True, exist_ok=True)
    for name, forecast in SCENARIOS.items():
        day_date = date.fromisoformat(forecast["daily"]["time"][0])
        day, card = rules.card(forecast, day_date)
        card["report"] = words.report(day, card)
        print(f"\n=== {name} ({day_date:%A %b %d})")
        print(rules.explain(day))
        print("Banner:", card["banner"], "(alert)" if card["banner_alert"] else "")
        print("Facts: ", " | ".join(f"{f['label']} {f['value']}" for col in card["facts"] for f in col))
        print("Outfit:", ", ".join(i["label"] for i in card["outfit"]), "|", card["tip"])
        if card["evening"]:
            print("Evening:", card["evening"])
        print("Report:", card["report"])
        if "--render" in sys.argv:
            path = out / f"{name}.json"
            path.write_text(json.dumps(forecast))
            subprocess.run([sys.executable, "build.py", "--forecast-file", str(path),
                            "--target", "today", "--now", f"{day_date}T06:00",
                            "--out", str(out / name)], check=True, capture_output=True)
