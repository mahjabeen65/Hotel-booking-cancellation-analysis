# Weather-Cancellation Analyzer

**What it does:** Fetches 2024 daily weather (rainfall, max temperature) for Goa and Manali from the
Open-Meteo Historical Weather API, joins it to each booking by (city, check-in date), and tests whether
heavy-rain or extreme-heat check-in days are associated with higher cancellation/no-show rates.

**Result:** Cancellation/no-show rate on bad-weather check-in days (rain >20mm or temp >35°C): 29.1%
(N=488) vs 25.3% on normal-weather days (N=1094) — a 1.15x relative lift. Breaking it down by city, the
effect is concentrated in Manali (23.5% -> 26.3% on bad-weather days) and present but smaller in Goa
(27.8% -> 29.7%).

**How to run:**
```
pip install pandas requests
python weather_cancellation_analyzer.py
```
Run from a directory containing `hotel_bookings.csv`. Output: console summary + `bookings_with_weather.csv`.

**Design decision:** One API call per city covering its full min-to-max check-in date range (not one call
per booking row) — Open-Meteo's archive endpoint returns a full daily time series per request, so batching
by city avoids ~1,500 redundant calls and respects the "don't hit the API once per row" instruction.

**Limitation:** ERA5 reanalysis data is a modeled estimate, not a station observation, so it can
under/overstate very localized rain events. Also, "heavy rain"/"extreme heat" thresholds (20mm, 35°C) are
reasonable defaults for Indian coastal/hill climates but not statistically tuned to this dataset.