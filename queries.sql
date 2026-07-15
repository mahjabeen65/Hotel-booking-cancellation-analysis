-- ============================================================
-- A-Q1: Highest realized-revenue property per city
-- Run against: flat CSV loaded as one table in DuckDB
--   (con.execute("CREATE TABLE bookings AS SELECT * FROM read_csv_auto('hotel_bookings.csv', nullstr='')"))
-- "Realized revenue" = Completed bookings only (Footnote 8), after excluding
-- the invalid-stay (Footnote 1) and zero-room (Footnote 3) data-error rows.
-- Grouping is done on property_id, never property_name (Footnote 4).
-- ============================================================

WITH realized AS (
    SELECT property_id, property_name, property_city, total_amount
    FROM bookings
    WHERE booking_status = 'Completed'
      AND num_rooms > 0
      AND checkout_date > checkin_date
),
agg AS (
    SELECT property_id,
           ANY_VALUE(property_name) AS property_name,   -- name is just a display label here
           property_city,
           SUM(total_amount) AS revenue
    FROM realized
    GROUP BY property_id, property_city                  -- property_id is the true grouping key
),
ranked AS (
    SELECT *,
           RANK() OVER (PARTITION BY property_city ORDER BY revenue DESC) AS rnk
    FROM agg
)
SELECT property_city, property_id, property_name, revenue
FROM ranked
WHERE rnk = 1
ORDER BY property_city;

-- ============================================================
-- A-Q2: Customers whose average gap between consecutive Completed
--       bookings (ordered by checkin_date) is under 30 days
-- ============================================================

WITH completed AS (
    SELECT customer_id, checkin_date,
           LAG(checkin_date) OVER (PARTITION BY customer_id ORDER BY checkin_date) AS prev_checkin
    FROM bookings
    WHERE booking_status = 'Completed'
      AND num_rooms > 0
      AND checkout_date > checkin_date
),
gaps AS (
    SELECT customer_id,
           DATE_DIFF('day', prev_checkin, checkin_date) AS gap_days
    FROM completed
    WHERE prev_checkin IS NOT NULL                       -- drop each customer's first booking (no prior gap)
),
per_customer AS (
    SELECT customer_id, AVG(gap_days) AS avg_gap
    FROM gaps
    GROUP BY customer_id
)
SELECT COUNT(*) AS customers_under_30d_avg_gap
FROM per_customer
WHERE avg_gap < 30;
