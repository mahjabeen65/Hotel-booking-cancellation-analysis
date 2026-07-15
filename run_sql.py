"""
Runs the Section 3 SQL queries against hotel_bookings.csv using DuckDB.

Run: python run_sql.py
Requires: pip install duckdb
Expects hotel_bookings.csv in the same folder as this script.
"""

import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE bookings AS SELECT * FROM read_csv_auto('hotel_bookings.csv', nullstr='')")
print("Loaded bookings table:", con.execute("SELECT COUNT(*) FROM bookings").fetchone()[0], "rows\n")

print("=" * 70)
print("A-Q1: Highest realized-revenue property per city")
print("=" * 70)
q1 = """
WITH realized AS (
    SELECT property_id, property_name, property_city, total_amount
    FROM bookings
    WHERE booking_status = 'Completed'
      AND num_rooms > 0
      AND checkout_date > checkin_date
),
agg AS (
    SELECT property_id, ANY_VALUE(property_name) AS property_name,
           property_city, SUM(total_amount) AS revenue
    FROM realized
    GROUP BY property_id, property_city
),
ranked AS (
    SELECT *, RANK() OVER (PARTITION BY property_city ORDER BY revenue DESC) AS rnk
    FROM agg
)
SELECT property_city, property_id, property_name, revenue
FROM ranked
WHERE rnk = 1
ORDER BY property_city;
"""
print(con.execute(q1).fetchdf().to_string(index=False))

print("\n" + "=" * 70)
print("A-Q2: Customers with average gap between Completed bookings < 30 days")
print("=" * 70)
q2 = """
WITH completed AS (
    SELECT customer_id, checkin_date,
           LAG(checkin_date) OVER (PARTITION BY customer_id ORDER BY checkin_date) AS prev_checkin
    FROM bookings
    WHERE booking_status = 'Completed'
      AND num_rooms > 0
      AND checkout_date > checkin_date
),
gaps AS (
    SELECT customer_id, DATE_DIFF('day', prev_checkin, checkin_date) AS gap_days
    FROM completed
    WHERE prev_checkin IS NOT NULL
),
per_customer AS (
    SELECT customer_id, AVG(gap_days) AS avg_gap
    FROM gaps
    GROUP BY customer_id
)
SELECT COUNT(*) AS customers_under_30d_avg_gap
FROM per_customer
WHERE avg_gap < 30;
"""
print(con.execute(q2).fetchdf().to_string(index=False))
