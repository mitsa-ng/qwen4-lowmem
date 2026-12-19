`access.log` in this directory is a web server log. Each valid line looks like:

    2026-03-01T12:00:03Z GET /api/users/42 200 12.5

that is: timestamp, method, path, status code, latency in milliseconds, separated by single spaces. A line is malformed only if it does not have exactly 5 fields, or its status is not an integer, or its latency is not a number; malformed lines are skipped. The timestamp, method and path are not checked.

Create `analyze.py` so that `python3 analyze.py LOGFILE` prints one JSON object to stdout with exactly these keys:

- `"requests"`: number of valid lines
- `"skipped"`: number of malformed lines (blank lines are not counted at all)
- `"error_rate"`: share of valid requests with status >= 500, rounded to 4 decimals
- `"top_paths"`: the 3 most requested normalized paths as `[path, count]` pairs, most requested first, ties broken by path in ascending order
- `"p95_ms"`: an object mapping each normalized path to the 95th percentile of its latencies, using the nearest-rank method (the value at rank `ceil(0.95 * n)` of the sorted latencies, 1-based), rounded to 2 decimals

Path normalization: drop the query string (everything from `?`), and replace every path segment made only of digits with `:id` (`/api/users/42/posts/7?x=1` becomes `/api/users/:id/posts/:id`).

Standard library only.
