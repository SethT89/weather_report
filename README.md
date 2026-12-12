# weather_report

Sofia's morning weather card.

Twice a day this repo builds a printable card for Arlington, TX: the day's
forecast, what to wear, and a short weather report for Sofia to read aloud.
The card is published to Cloudflare, and a Feather ESP32-S3 in a cardboard box
downloads it and prints it on the home printer when she holds the button.

## How it works

1. **GitHub Actions** runs on a schedule (5:30 AM and 4:00 PM Central, plus a
   6:00 AM backup and an on-demand "build now").
2. The build fetches the forecast from Open-Meteo, picks the outfit and the
   weather report words, fills in the HTML card template, renders it with a
   headless browser, and converts it to the printer's format (PWG raster).
3. The card is uploaded to **Cloudflare R2**. A small **Cloudflare Worker**
   hands it to the Feather only when the Feather sends its secret key.

Cards are written for the day they describe ("Saturday, December 12"),
not for the time they print.
