# V30.1 Operational Health

GET /health/live/ checks web process response without database access. GET /health/ready/ checks SELECT 1 and returns 503 on database failure. Public responses expose only status. GET /operations/ is restricted to Django staff and displays point-in-time database probe duration. No migration required. Configure deployment probes separately. This is not historical uptime monitoring, migration readiness, or a bounded-time database probe.

## V30.2
Run `python manage.py migrate --noinput`, then schedule `python manage.py sample_health` externally (e.g. every minute). No public request writes samples. Staff history reports last 24 hours and latest 100 samples. Success percentage is observed samples only, not uptime. Database outages may prevent persistence; use independent external monitoring. No retention job yet.

## V30.3 retention
`python manage.py purge_operational_data` previews only. Add `--apply` to delete. Defaults: health 30 days, security buckets 180 days; override with `--health-days` and `--security-days`. Global administrator CLI only, not a tenant API. Does not delete investigations, cases, decisions, audit events or credentials. No automatic scheduling; review legal retention requirements and backups before applying. Large purges are not batched.

## V30.4
Developer Portal supports expiry on issuance and rotation (1–365 days), immediate old-token invalidation, and one-time display. Revoked keys cannot rotate. Coordinate rotation with integration clients; no grace period. Browser smoke verifies old token rejected and new token accepted.

## V30.5
CI loopback-only HTTP benchmark: 100 readiness requests, 240 authenticated synthetic analyses, then 30 requests testing the remaining per-key quota. Reports p50/p95/p99/max and throughput; status counts are gates, latency is informational on shared runners. Fixed-window boundary assumes batches complete within one minute. Not production capacity or sustained load evidence. Rotation browser smoke now waits for new token visibility before reading it.

## V30.6.1
CI uses the same two synchronous Gunicorn workers as the Docker image. PostgreSQL connection lifetime defaults to zero (close at request end); DJANGO_DB_CONN_MAX_AGE can override it after sizing the connection budget. Load test retains all 370 requests and original client concurrency. Samples pg_stat_activity every 50ms; observed peak is not an exact maximum. No database connection limit increase. Production performance remains unverified.
