#!/usr/bin/env bash
set -euo pipefail
# This drill is deliberately limited to the disposable GitHub Actions service.
[[ "${GITHUB_ACTIONS:-}" == true && "${DATABASE_URL:-}" == "postgresql://pixshield:ci-only@localhost:5432/pixshield" ]] || { echo "CI database required"; exit 1; }
[[ "${PG_CONTAINER:-}" =~ ^[a-f0-9]{12,64}$ ]] || { echo "CI service container required"; exit 1; }
pg(){ docker exec -i -e PGPASSWORD=ci-only "$PG_CONTAINER" "$@"; }
python manage.py shell < tests/recovery_attestations_seed.py
python manage.py shell < tests/recovery_disputes_verify.py
python manage.py shell < tests/recovery_dossier_seed.py
pg pg_dump --version
pg pg_restore --version
tmp=$(mktemp -d)
chmod 700 "$tmp"
python manage.py shell < tests/recovery_attestations_verify.py > "$tmp/attestations.original"
python manage.py shell < tests/recovery_dossier_verify.py > "$tmp/dossier.original"
target="pixshield_restore_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}"
created=0
cleanup(){ if [[ "$created" == 1 ]]; then pg dropdb -U pixshield --if-exists "$target"; fi; rm -rf "$tmp"; }
trap cleanup EXIT
pg pg_dump -U pixshield --format=custom --no-owner --no-acl pixshield > "$tmp/backup.dump"
sha256sum "$tmp/backup.dump" > "$tmp/backup.sha256"
sha256sum -c "$tmp/backup.sha256"
pg createdb -U pixshield "$target"
created=1
pg pg_restore -U pixshield --exit-on-error --no-owner --no-acl --dbname="$target" < "$tmp/backup.dump"
for table in django_migrations auth_user pixshield_organization pixshield_investigation pixshield_case pixshield_integrationkey pixshield_securityevent pixshield_commercialtransaction pixshield_transactionevidence pixshield_evidencerelationship pixshield_evidenceamount pixshield_partydeclaration pixshield_verificationsource pixshield_attestationkey pixshield_evidenceattestation pixshield_financialdispute pixshield_disputeworkflow pixshield_dossiersnapshot; do
  original=$(pg psql -U pixshield -X -At -v ON_ERROR_STOP=1 -d pixshield -c "SELECT count(*) FROM $table")
  restored=$(pg psql -U pixshield -X -At -v ON_ERROR_STOP=1 -d "$target" -c "SELECT count(*) FROM $table")
  [[ "$original" == "$restored" ]] || { echo "Mismatch: $table"; exit 1; }
  echo "RECOVERY_COUNT $table $restored"
done
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py migrate --check
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py check
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py shell -c 'from pixshield.models import TransactionEvidence; from pixshield.evidence_integrity import integrity_status; e=TransactionEvidence.objects.get(commercial_transaction__reference="recovery-fixture"); assert integrity_status(e)=="match"; print("RECOVERY_EVIDENCE integrity verified")'
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py shell < tests/recovery_attestations_verify.py > "$tmp/attestations.restored"
cmp "$tmp/attestations.original" "$tmp/attestations.restored"
cat "$tmp/attestations.restored"
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py shell < tests/recovery_disputes_verify.py
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py shell < tests/recovery_dossier_verify.py > "$tmp/dossier.restored"
cmp "$tmp/dossier.original" "$tmp/dossier.restored"
cat "$tmp/dossier.restored"
echo "RECOVERY_RESULT restore verified"
