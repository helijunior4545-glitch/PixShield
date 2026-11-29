# V30.1 Operational Health

GET /health/live/ checks web process response without database access. GET /health/ready/ checks SELECT 1 and returns 503 on database failure. Public responses expose only status. GET /operations/ is restricted to Django staff and displays point-in-time database probe duration. No migration required. Configure deployment probes separately. This is not historical uptime monitoring, migration readiness, or a bounded-time database probe.
