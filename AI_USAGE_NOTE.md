# AI Usage Note

Used Claude to draft the initial Open-Meteo API wrapper and the city-batched fetch loop.

What I had to fix in the AI's output:
1. First draft called the API once per booking row (1,582 calls) — rewrote to batch one call per
   city covering the full min-to-max check-in date range, then merge back, per the assignment's
   explicit instruction not to hit the API per row.
2. First draft didn't handle a missing `"daily"` key in the JSON response (would `KeyError` and crash
   on a malformed/empty response) — added an explicit check that returns an empty DataFrame instead.
3. First draft's retry logic retried on ALL exceptions including 4xx HTTP errors (which won't succeed
   on retry) — split into retryable (timeout/connection) vs non-retryable (HTTP/parse errors) so it
   doesn't waste 3 attempts on a request that's never going to succeed.
4. Verified the merge join keys manually (normalized both sides to midnight `datetime64`, since the
   booking CSV's `checkin_date` and the API's `daily.time` strings needed identical dtypes before
   joining) — the first draft compared a string column to a `datetime` column, which silently
   produced zero matches.
