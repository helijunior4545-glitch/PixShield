# PixShield V30 — release candidate

Status: candidate; not a production certification. Release requires successful CI on the release commit.

## Release gates
- Django checks, migration drift check, migrations and full test suite.
- Playwright browser smoke including credential rotation.
- 370 HTTP requests: 100 readiness, 240 analysis, 30 quota (20 accepted and 10 rejected).
- PostgreSQL connection sampling, no unexpected HTTP errors.
- Native PostgreSQL 16 backup, checksum, isolated restore, table counts and Django checks.
- Docker build and dependency audit.

## Deployment
Set DJANGO_DEBUG=0, a strong DJANGO_SECRET_KEY, DATABASE_URL, allowed hosts and trusted HTTPS origins. Apply migrations with python manage.py migrate --noinput before switching traffic. Use /health/live/ and /health/ready/ for separate probes. Restrict /operations/ to staff. Schedule sample_health externally and preview purge_operational_data before enabling deletion. Default connection lifetime is zero; size the database connection budget before changing it.

## Evidence and limits
Previous commit fcfeb11: 218 tests passed; 370 HTTP requests returned expected statuses; observed peak four database connections; backup step blocked by missing runner package. Native recovery correction fbb326f must pass before release. CI performance is not a production SLA. No live banking integration, confirmed fraud probability, production backup scheduling, encryption, PITR or failover certification. Synthetic heuristics require human review.

## Rollback
Record deployed image digest and migration state, take a verified backup, and retain the previous image. Prefer forward fixes for schema changes; do not reverse migrations or restore over production without a reviewed recovery plan. Validate readiness and tenant access after cutover.
