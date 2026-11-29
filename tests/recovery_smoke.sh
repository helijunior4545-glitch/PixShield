#!/usr/bin/env bash
set -euo pipefail
# This drill is deliberately limited to the disposable GitHub Actions service.
[[ "${GITHUB_ACTIONS:-}" == true && "${DATABASE_URL:-}" == "postgresql://pixshield:ci-only@localhost:5432/pixshield" ]] || { echo "CI database required"; exit 1; }
export PGPASSWORD=ci-only
export PGHOST=localhost PGPORT=5432 PGUSER=pixshield
tmp=$(mktemp -d)
chmod 700 "$tmp"
target="pixshield_restore_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}"
created=0
cleanup(){ if [[ "$created" == 1 ]]; then dropdb --if-exists "$target"; fi; rm -rf "$tmp"; }
trap cleanup EXIT
pg_dump --format=custom --no-owner --no-acl --file="$tmp/backup.dump" pixshield
sha256sum "$tmp/backup.dump" > "$tmp/backup.sha256"
sha256sum -c "$tmp/backup.sha256"
createdb "$target"
created=1
pg_restore --exit-on-error --no-owner --no-acl --dbname="$target" "$tmp/backup.dump"
for table in django_migrations auth_user pixshield_organization pixshield_investigation pixshield_case pixshield_integrationkey pixshield_securityevent; do
  original=$(psql -X -At -v ON_ERROR_STOP=1 -d pixshield -c "SELECT count(*) FROM $table")
  restored=$(psql -X -At -v ON_ERROR_STOP=1 -d "$target" -c "SELECT count(*) FROM $table")
  [[ "$original" == "$restored" ]] || { echo "Mismatch: $table"; exit 1; }
  echo "RECOVERY_COUNT $table $restored"
done
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py migrate --check
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py check
echo "RECOVERY_RESULT restore verified"
