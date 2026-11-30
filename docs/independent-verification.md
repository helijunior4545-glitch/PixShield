# V33.1 — Independent verification planning

GET /api/organizations/<org>/commercial-transactions/<transaction>/verification-plan/

Maps evidence categories to candidate source types and explicit verification requirements. Candidate types are not registered providers or trust anchors. A matching local hash does not authenticate a source. No external network calls, credentials, signed attestations or independent verification are implemented. All conclusions remain inconclusive. Read-only, tenant-scoped, first 500 records with truncation. No migration.

Next: authorized source registry, signed attestations, replay protection, independent corroboration and adversarial validation.

## V33.2
Tenant-scoped source registry. Owner-only registration and irreversible revocation; members can read. Source types and evidence scopes constrained by METHODS. Idempotent reference, conflicting changes rejected, audited writes. Registration is administrative only: identity, independence and attestation eligibility remain false. No public keys, external calls or verified provider identities yet. Migration 0022 required.
