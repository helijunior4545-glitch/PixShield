# V30.1 Operational Health

GET /health/live/ checks web process response without database access. GET /health/ready/ checks SELECT 1 and returns 503 on database failure. Public responses expose only status. GET /operations/ is restricted to Django staff and displays point-in-time database probe duration. No migration required. Configure deployment probes separately. This is not historical uptime monitoring, migration readiness, or a bounded-time database probe.

## V30.2
Run `python manage.py migrate --noinput`, then schedule `python manage.py sample_health` externally (e.g. every minute). No public request writes samples. Staff history reports last 24 hours and latest 100 samples. Success percentage is observed samples only, not uptime. Database outages may prevent persistence; use independent external monitoring. No retention job yet.
