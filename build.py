"""Builds Sofia's weather card.

    python build.py                     # build for today (or tomorrow after 3 PM)
    python build.py --target tomorrow   # force a day
    python build.py --scheduled         # only build if it's one of the build times
    python build.py --forecast-file tests/sample_forecast.json --now 2026-12-11T16:00

Writes out/card.pwg (for the printer), out/card.png (preview) and out/status.json.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import requests
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from PIL import Image

import cloud
import pwg
import rules
import settings as S
import words

HERE = Path(__file__).parent
TEMPLATE_DIR = HERE / "template"
DPI = 600
PAGE_W, PAGE_H = 816, 1056            # letter page in CSS pixels (96 per inch)

# Scheduled runs happen at several UTC times (to cover daylight saving).
# Only the ones that land in these local windows actually build.
BUILD_WINDOWS = [((5, 15), (7, 0)), ((15, 45), (17, 15))]


def fetch_forecast():
    response = requests.get("https://api.open-meteo.com/v1/forecast", timeout=30, params={
        "latitude": S.LATITUDE, "longitude": S.LONGITUDE, "timezone": S.TIMEZONE,
        "temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "precipitation_unit": "inch",
        "forecast_days": 3,
        "hourly": "temperature_2m,apparent_temperature,precipitation_probability,weather_code,snowfall",
        "daily": ("weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,"
                  "sunrise,sunset,wind_speed_10m_max,snowfall_sum"),
    })
    response.raise_for_status()
    return response.json()


def icon(name):
    svg = (TEMPLATE_DIR / "icons" / f"{name}.svg").read_text()
    return Markup(svg[svg.index("<svg"):])


def render_html(context):
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=True)
    html = env.get_template("card.html").render(icon=icon, **context)
    page = TEMPLATE_DIR / "_rendered.html"          # next to the fonts, so they load
    page.write_text(html)
    return page


FIT_SCRIPT = """() => {
    const card = document.getElementById('card');
    let zoom = 1.6;
    card.style.zoom = zoom;
    while (zoom > 0.8 && card.getBoundingClientRect().bottom > %d) {
        zoom -= 0.02;
        card.style.zoom = zoom;
    }
    return Math.round(zoom * 100) / 100;
}""" % (PAGE_H - 16)


def screenshot(page_file):
    """Renders the page at printer resolution. Returns (grayscale pixels, zoom used)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH"))
        page = browser.new_page(viewport={"width": PAGE_W, "height": PAGE_H},
                                device_scale_factor=DPI / 96)
        page.goto(page_file.as_uri())
        page.evaluate("document.fonts.ready")
        zoom = page.evaluate(FIT_SCRIPT)
        png = page.screenshot(full_page=False)
        browser.close()
    from io import BytesIO
    image = Image.open(BytesIO(png)).convert("L")
    return np.asarray(image, dtype=np.uint8), zoom


def in_build_window(now):
    minutes = now.hour * 60 + now.minute
    return any(h1 * 60 + m1 <= minutes < h2 * 60 + m2 for (h1, m1), (h2, m2) in BUILD_WINDOWS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["auto", "today", "tomorrow"], default="auto")
    parser.add_argument("--scheduled", action="store_true", help="skip unless it's a build time")
    parser.add_argument("--forecast-file", help="use a saved forecast instead of fetching")
    parser.add_argument("--now", help="pretend it's this local time (for testing)")
    parser.add_argument("--out", default="out")
    parser.add_argument("--upload", action="store_true", help="put the card in Cloudflare KV")
    args = parser.parse_args()

    tz = ZoneInfo(S.TIMEZONE)
    now = datetime.fromisoformat(args.now).replace(tzinfo=tz) if args.now else datetime.now(tz)
    if args.scheduled and not in_build_window(now):
        print(f"{now:%I:%M %p} local is not a build time. Nothing to do.")
        return 0

    target = args.target
    if target == "auto":
        target = "tomorrow" if now.hour >= S.TOMORROW_AFTER_HOUR else "today"
    day_date = now.date() + timedelta(days=1 if target == "tomorrow" else 0)
    print(f"Building the card for {day_date:%A %B %d} ({target}), local time {now:%I:%M %p}")

    if args.upload and not cloud.available():
        print("No CLOUDFLARE_API_TOKEN, so the card won't be uploaded.")
        args.upload = False
    if args.scheduled and args.upload:
        status = cloud.current_status()
        if status and status.get("date") == day_date.isoformat():
            built = datetime.fromisoformat(status["built_at"])
            if now - built < timedelta(minutes=S.SKIP_IF_BUILT_WITHIN_MINUTES):
                print(f"A card for this day was already built at {built:%I:%M %p}. Skipping.")
                return 0

    forecast = (json.loads(Path(args.forecast_file).read_text()) if args.forecast_file
                else fetch_forecast())
    day, context = rules.card(forecast, day_date)
    print(rules.explain(day))
    context["report"] = words.report(day, context)
    print("Banner:", context["banner"])
    print("Facts:", " | ".join(f"{f['label']} {f['value']}" for col in context["facts"] for f in col))
    print("Outfit:", ", ".join(i["label"] for i in context["outfit"]), "|", context["tip"])
    if context["evening"]:
        print("Evening:", context["evening"])
    print("Report:", context["report"])

    pixels, zoom = screenshot(render_html(context))
    data = pwg.encode(pixels, DPI)
    assert np.array_equal(pwg.decode(data), pixels), "PWG file didn't decode back correctly"

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "card.pwg").write_bytes(data)
    Image.fromarray(pixels).resize((PAGE_W * 2, PAGE_H * 2), Image.LANCZOS).save(out / "card.png")
    status = {
        "date": day_date.isoformat(),
        "built_at": now.isoformat(timespec="seconds"),
        "bytes": len(data),
        "zoom": zoom,
        "banner": context["banner"],
    }
    (out / "status.json").write_text(json.dumps(status, indent=2))
    print(f"Done: {len(data):,} bytes, zoom {zoom}. Files in {out}/")
    if args.upload:
        cloud.upload(out)
        print("Card is live in Cloudflare KV.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
