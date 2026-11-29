# Backup and recovery — V30.6

CI runs a PostgreSQL custom-format dump, SHA-256 check, restore into a newly created disposable database, seven table count comparisons, migration check and Django system check. It deletes the temporary dump and restored database. No production connection is accepted by the drill.

## Production runbook (manual, not executed by CI)

Use PostgreSQL client tools compatible with the server version. Obtain credentials from a protected secret store, not command-line literals. Create an encrypted, access-controlled backup destination and set restrictive permissions. Run pg_dump --format=custom --no-owner --no-acl against the authorized source. Record a checksum separately; a checksum is not proof of authenticity. Store encrypted copies off-host and verify periodically.

Restore only to a new isolated database with pg_restore --exit-on-error --no-owner --no-acl. Verify migrations, representative records, tenant boundaries and application login before any controlled cutover. Never overwrite a live database during a drill. Back up deployment configuration and application secrets separately, including the Django signing key, with appropriate access controls.

Define retention, RPO and RTO with the operator. This drill does not implement scheduled production backups, encryption, point-in-time recovery, or failover. Table counts are a limited consistency check, not complete semantic verification.

## V30.6.2
CI uses docker exec against the exact PostgreSQL service container ID supplied by GitHub Actions. Native pg_dump and pg_restore stream the custom archive through a private temporary directory on the runner; no apt package installation is needed. Django checks still connect to the restored database through the mapped localhost port.
