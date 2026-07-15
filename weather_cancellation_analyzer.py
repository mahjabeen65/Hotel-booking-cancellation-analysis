"""
Weather-Cancellation Analyzer (Set A)
======================================
Tests whether heavy-rain or extreme-temperature days on the check-in date are
associated with higher cancellation / no-show rates, for Goa and Manali
check-ins in 2024.

API: Open-Meteo Historical Weather (ERA5) — free, no key.
     https://archive-api.open-meteo.com/v1/era5

Run:
    python weather_cancellation_analyzer.py
Requires:
    pip install pandas requests
"""

import time
import requests
import pandas as pd

# ----------------------------------------------------------------------
# 1. City -> coordinates mapping (mapped by hand; only the two cities we need)
# ----------------------------------------------------------------------
CITY_COORDS = {
    "Goa": (15.2993, 74.1240),
    "Manali": (32.2432, 77.1892),
}

API_URL = "https://archive-api.open-meteo.com/v1/era5"


def fetch_weather(city: str, lat: float, lon: float, start_date: str, end_date: str,
                   max_retries: int = 3, timeout: int = 15) -> pd.DataFrame:
    """
    Fetch one batched call per city covering the FULL date range needed
    (not one call per row / per date) -- as instructed.
    Returns a DataFrame with columns: date, precipitation_sum, temp_max, city.
    Returns an empty DataFrame (not a crash) on repeated failure.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "precipitation_sum,temperature_2m_max",
        "timezone": "Asia/Kolkata",
    }

    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(API_URL, params=params, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
            daily = data.get("daily", {})
            if not daily or "time" not in daily:
                print(f"[warn] {city}: response had no 'daily' block, skipping.")
                return pd.DataFrame(columns=["date", "precipitation_sum", "temp_max", "city"])

            df = pd.DataFrame({
                "date": daily.get("time", []),
                "precipitation_sum": daily.get("precipitation_sum", []),
                "temp_max": daily.get("temperature_2m_max", []),
            })
            df["city"] = city
            return df

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            print(f"[warn] {city}: network issue on attempt {attempt}/{max_retries} ({e}). Retrying...")
            time.sleep(2 * attempt)
        except requests.exceptions.HTTPError as e:
            print(f"[warn] {city}: HTTP error {e}. Not retrying.")
            break
        except (ValueError, KeyError) as e:
            print(f"[warn] {city}: malformed JSON response ({e}). Not retrying.")
            break

    # All retries exhausted / non-retryable error -> return empty frame, don't crash the run
    print(f"[error] {city}: could not fetch weather data after {max_retries} attempts. "
          f"Continuing with missing weather for this city.")
    return pd.DataFrame(columns=["date", "precipitation_sum", "temp_max", "city"])


def load_bookings(path: str = "hotel_bookings.csv") -> pd.DataFrame:
    df = pd.read_csv(path, keep_default_na=False, na_values=["", "NaN", "NULL"])
    for c in ["checkin_date", "checkout_date", "booking_date"]:
        df[c + "_dt"] = pd.to_datetime(df[c], errors="coerce")
    # standard data-quality cleaning (footnotes 1, 3)
    df = df[(df["checkout_date_dt"] > df["checkin_date_dt"]) & (df["num_rooms"] > 0)].copy()
    return df


def main():
    bookings = load_bookings()

    sample = bookings[
        (bookings["property_city"].isin(CITY_COORDS.keys())) &
        (bookings["checkin_date_dt"].dt.year == 2024)
    ].copy()
    print(f"Sample size (Goa + Manali, 2024 check-ins): {len(sample)}")

    # ------------------------------------------------------------------
    # 2. Batch fetch: ONE API call per city covering the full date range
    #    needed for that city (not one call per row).
    # ------------------------------------------------------------------
    weather_frames = []
    for city, (lat, lon) in CITY_COORDS.items():
        city_dates = sample.loc[sample["property_city"] == city, "checkin_date_dt"]
        if city_dates.empty:
            continue
        start_date = city_dates.min().strftime("%Y-%m-%d")
        end_date = city_dates.max().strftime("%Y-%m-%d")
        print(f"Fetching weather for {city}: {start_date} -> {end_date} ...")
        wf = fetch_weather(city, lat, lon, start_date, end_date)
        weather_frames.append(wf)

    weather = pd.concat(weather_frames, ignore_index=True) if weather_frames else pd.DataFrame(
        columns=["date", "precipitation_sum", "temp_max", "city"])

    if weather.empty:
        print("[error] No weather data could be fetched for any city. "
              "Exiting cleanly without crashing -- check network connectivity.")
        return

    weather["date"] = pd.to_datetime(weather["date"])

    # ------------------------------------------------------------------
    # 3. Merge weather back onto bookings via (city, checkin_date)
    # ------------------------------------------------------------------
    sample["checkin_date_only"] = sample["checkin_date_dt"].dt.normalize()
    merged = sample.merge(
        weather,
        left_on=["property_city", "checkin_date_only"],
        right_on=["city", "date"],
        how="left",
    )

    missing_weather = merged["precipitation_sum"].isna().sum()
    print(f"Bookings successfully matched to a weather record: "
          f"{len(merged) - missing_weather}/{len(merged)} "
          f"({missing_weather} unmatched, e.g. dates outside ERA5 coverage)")

    # ------------------------------------------------------------------
    # 4. Define weather-event flags and compute the insight
    # ------------------------------------------------------------------
    HEAVY_RAIN_MM = 20.0      # >20mm/day is widely used as a "heavy rain" threshold in India
    EXTREME_TEMP_C = 35.0     # >35C max temp counted as an extreme-heat day

    merged["heavy_rain"] = merged["precipitation_sum"] > HEAVY_RAIN_MM
    merged["extreme_temp"] = merged["temp_max"] > EXTREME_TEMP_C
    merged["bad_weather"] = merged["heavy_rain"] | merged["extreme_temp"]
    merged["is_cancel_or_noshow"] = merged["booking_status"].isin(["Cancelled", "No-Show"])

    valid = merged.dropna(subset=["precipitation_sum", "temp_max"])

    rate_bad = valid.loc[valid["bad_weather"], "is_cancel_or_noshow"].mean()
    rate_good = valid.loc[~valid["bad_weather"], "is_cancel_or_noshow"].mean()
    n_bad = valid["bad_weather"].sum()
    n_good = (~valid["bad_weather"]).sum()

    print("\n" + "=" * 60)
    print("INSIGHT: Cancellation/No-Show rate by check-in-day weather")
    print("=" * 60)
    print(f"Bad-weather check-in days  (rain>{HEAVY_RAIN_MM}mm or temp>{EXTREME_TEMP_C}C): "
          f"N={n_bad}, cancel/no-show rate = {rate_bad:.1%}")
    print(f"Normal-weather check-in days:                              "
          f"N={n_good}, cancel/no-show rate = {rate_good:.1%}")
    if pd.notna(rate_bad) and pd.notna(rate_good) and rate_good > 0:
        print(f"Relative lift: {rate_bad / rate_good:.2f}x")

    # breakdown by city since Goa (monsoon) vs Manali (different climate) likely differ
    print("\nBy city:")
    city_breakdown = valid.groupby(["property_city", "bad_weather"])["is_cancel_or_noshow"].agg(["mean", "count"])
    print(city_breakdown)

    merged.to_csv("bookings_with_weather.csv", index=False)
    print("\nSaved merged dataset to project/bookings_with_weather.csv")


if __name__ == "__main__":
    main()
