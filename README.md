# Hotel Booking Cancellation Analysis

End-to-end analysis of 12,000 hotel booking records to diagnose why platform-wide cancellations (19.15%) run well above the 12% industry benchmark — covering data cleaning, root-cause analysis, SQL, a live weather-API integration, and an interactive Power BI dashboard.

## Key Finding

Goa's cancellation rate spikes to **37–51%** during June–August (monsoon season), against a **15–25%** baseline everywhere else on the platform. Three competing explanations were tested — lead time, booking-channel mix, and a city × season interaction — and only the interaction effect explains the spike. This was independently confirmed with live weather data: check-in days with heavy rain or extreme heat show a **29.1%** cancel/no-show rate vs **25.3%** on normal days (1.15x lift).

## Project Structure

```
├── code/
│   ├── analysis.py          # Data cleaning + Section 1/2 analysis, generates charts
│   ├── schema.sql           # Normalized database schema (customers, properties, bookings, reviews)
│   ├── queries.sql          # SQL queries: top revenue property per city, repeat-customer cadence
│   └── run_sql.py           # Runs queries.sql against the CSV via DuckDB
├── project/
│   ├── weather_cancellation_analyzer.py   # Open-Meteo API integration + insight
│   ├── bookings_with_weather.csv          # Output: bookings merged with weather data
│   ├── README.md
│   └── AI_USAGE_NOTE.md
├── charts/
│   ├── A1_city_month_heatmap.png
│   └── A1_channel_leadtime_bar.png
├── hotel_bookings_for_powerbi.xlsx   # Cleaned dataset + helper columns, ready for BI tools
├── answers.docx                       # Full write-up: data quality, case study, SQL results
└── Hotel_Booking_Analysis_Report.pdf  # Detailed report with methodology, code, and dashboard
```

## Tech Stack

- **Python** (pandas, matplotlib, seaborn) — data cleaning and exploratory analysis
- **SQL** (DuckDB) — schema design and analytical queries
- **Open-Meteo Historical Weather API** — live weather data, no key required
- **Power BI** — interactive dashboard with DAX measures

## How to Run

**Analysis + charts:**
```bash
pip install pandas matplotlib seaborn
cd code
python analysis.py
```

**SQL queries:**
```bash
pip install duckdb
cd code
python run_sql.py
```

**Weather mini-project:**
```bash
pip install pandas requests
cd project
python weather_cancellation_analyzer.py
```

All three expect `hotel_bookings.csv` in the same folder they're run from.

## Data Quality Issues Found & Handled

| Issue | Count | Handling |
|---|---|---|
| Invalid stays (checkout ≤ check-in) | 120 | Excluded from all analysis |
| Zero-room bookings | 60 | Excluded from all analysis |
| Booking date before signup date | 163 | Flagged |
| Reviews on Cancelled bookings | 50 | Flagged |
| Review rating scale mismatch (1–10 vs 1–5) | — | Normalized to common 1–5 scale |
| Cancelled/No-Show rows inflating revenue | ~30% overstatement | Filtered to `Completed` only |

## Dashboard

Interactive Power BI dashboard with a city slicer, cancellation-rate heatmap (city × month), booking-channel comparison, and weather-impact comparison.

<img width="1372" height="700" alt="Screenshot 2026-07-05 211351" src="https://github.com/user-attachments/assets/563238e7-45cc-4667-b9b5-2d8c713bcc7d" />


## Recommendation

Target Goa and Kochi bookings (June–September, OTA/Travel Agent channels — 2.8% of platform, 34.3% cancellation rate) with a weather-indexed cancellation policy. Estimated impact: 0.3–0.5 percentage-point reduction in platform-wide cancellation rate; a second, higher-volume initiative is needed to fully close the board's 5pp target.
