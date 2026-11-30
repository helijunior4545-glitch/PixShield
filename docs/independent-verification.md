# V33.1 — Independent verification planning

GET /api/organizations/<org>/commercial-transactions/<transaction>/verification-plan/

Maps evidence categories to candidate source types and explicit verification requirements. Candidate types are not registered providers or trust anchors. A matching local hash does not authenticate a source. No external network calls, credentials, signed attestations or independent verification are implemented. All conclusions remain inconclusive. Read-only, tenant-scoped, first 500 records with truncation. No migration.

Next: authorized source registry, signed attestations, replay protection, independent corroboration and adversarial validation.
