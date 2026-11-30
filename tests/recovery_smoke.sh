#!/usr/bin/env bash
set -euo pipefail
# This drill is deliberately limited to the disposable GitHub Actions service.
[[ "${GITHUB_ACTIONS:-}" == true && "${DATABASE_URL:-}" == "postgresql://pixshield:ci-only@localhost:5432/pixshield" ]] || { echo "CI database required"; exit 1; }
[[ "${PG_CONTAINER:-}" =~ ^[a-f0-9]{12,64}$ ]] || { echo "CI service container required"; exit 1; }
pg(){ docker exec -i -e PGPASSWORD=ci-only "$PG_CONTAINER" "$@"; }
python manage.py shell -c 'from django.contrib.auth import get_user_model; from pixshield.models import Organization,CommercialTransaction,TransactionEvidence; from pixshield.evidence_integrity import record_digest; u=get_user_model().objects.get(username="ci-owner"); o=Organization.objects.create(name="Recovery evidence fixture"); t=CommercialTransaction.objects.create(organization=o,reference="recovery-fixture",amount_cents=100); e=TransactionEvidence.objects.create(commercial_transaction=t,actor=u,kind="payment",source_reference="fixture",content_sha256="a"*64); e.record_sha256=record_digest(e); e.save(update_fields=["record_sha256"])'
pg pg_dump --version
pg pg_restore --version
tmp=$(mktemp -d)
chmod 700 "$tmp"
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
for table in django_migrations auth_user pixshield_organization pixshield_investigation pixshield_case pixshield_integrationkey pixshield_securityevent pixshield_commercialtransaction pixshield_transactionevidence pixshield_evidencerelationship pixshield_evidenceamount pixshield_partydeclaration pixshield_verificationsource pixshield_attestationkey pixshield_evidenceattestation; do
  original=$(pg psql -U pixshield -X -At -v ON_ERROR_STOP=1 -d pixshield -c "SELECT count(*) FROM $table")
  restored=$(pg psql -U pixshield -X -At -v ON_ERROR_STOP=1 -d "$target" -c "SELECT count(*) FROM $table")
  [[ "$original" == "$restored" ]] || { echo "Mismatch: $table"; exit 1; }
  echo "RECOVERY_COUNT $table $restored"
done
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py migrate --check
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py check
DATABASE_URL="postgresql://pixshield:ci-only@localhost:5432/$target" python manage.py shell -c 'from pixshield.models import TransactionEvidence; from pixshield.evidence_integrity import integrity_status; e=TransactionEvidence.objects.get(commercial_transaction__reference="recovery-fixture"); assert integrity_status(e)=="match"; print("RECOVERY_EVIDENCE integrity verified")'
echo "RECOVERY_RESULT restore verified"
