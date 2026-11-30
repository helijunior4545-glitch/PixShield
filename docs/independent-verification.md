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
