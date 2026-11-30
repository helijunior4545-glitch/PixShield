# V33.1 — Independent verification planning

GET /api/organizations/<org>/commercial-transactions/<transaction>/verification-plan/

Maps evidence categories to candidate source types and explicit verification requirements. Candidate types are not registered providers or trust anchors. A matching local hash does not authenticate a source. No external network calls, credentials, signed attestations or independent verification are implemented. All conclusions remain inconclusive. Read-only, tenant-scoped, first 500 records with truncation. No migration.

Next: authorized source registry, signed attestations, replay protection, independent corroboration and adversarial validation.

## V33.2
Tenant-scoped source registry. Owner-only registration and irreversible revocation; members can read. Source types and evidence scopes constrained by METHODS. Idempotent reference, conflicting changes rejected, audited writes. Registration is administrative only: identity, independence and attestation eligibility remain false. No public keys, external calls or verified provider identities yet. Migration 0022 required.

## V33.3
Ed25519 signature preview using canonical ASCII JSON bound to organization, source, transaction, evidence, record hash, content hash and position. Strict hex encoding. Requires active scoped source and matching local integrity. Caller-supplied public key is deliberately unregistered: signature match is not source authentication. No persistence, key enrollment, timestamp, nonce, replay protection or independent corroboration. No migration. cryptography dependency added.

## V33.3.1
CI dependency audit 46334488172 reported PYSEC-2026-3552, 3553 and 3554 in cryptography 48.0.1. Raise minimum to 50.0.0, the highest reported fix version; retain audit without exclusions. Functional and security revalidation required before V33.4.

## V33.4
Owner enrollment of one immutable administrative public key per source. Signed v2 payload includes UUID nonce and UTC timestamp; acceptance window five minutes past, thirty seconds future. Persist signature and record digest; unique key/nonce and organization row lock reject replay. Source revocation blocks new submissions. No verified institutional identity, key rotation, independent corroboration, or dedicated concurrent test yet. Migration 0023 required.

## V33.5
Read-only evidence corroboration revalidates stored signatures, current source scope/revocation and evidence integrity. Groups identical public keys, deduplicates positions, flags contradictory positions and shared keys. Bounded to 500 attestations; truncated results cannot claim alignment. Distinct keys are not proof of institutional independence; all conclusions remain inconclusive. No migration. No external identity verification or automatic decision.

## V33.6
Read-only verification workspace at /verification-workspace/, linked from commercial investigation. Membership-scoped selectors, source registry, verification plan and corroboration summaries, exclusion reasons and truncation warnings. Clears stale and partial results on selection or failure. Administrative writes and individual attestation records remain API-only; browser integration testing planned for V33.7. No migration.

## V33.7
PostgreSQL concurrent replay and distinct-nonce tests, verification workspace browser integration and fail-closed checks, and restored row counts for verification sources, keys and attestations. Recovery counts do not prove restored signature validity; institutional identity and key rotation remain outside this milestone. No migration.

## V33.7.1
The disposable CI recovery drill seeds two Ed25519 keys and contradictory signed attestations, verifies evidence seals, tenant and record binding, both signatures and the inconclusive conflict pattern before and after restore, and compares canonical fixture fingerprints. Private keys are ephemeral and not persisted. This is fixture assurance, not institutional authentication or exhaustive production recovery certification. No migration.
