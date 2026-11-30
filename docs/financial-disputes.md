# Financial Dispute Investigation Engine — V34.1

Register operator-attributed buyer, seller or unknown claims against a tenant-scoped commercial transaction. Integer cents, positive and no greater than original transaction amount; multiple claims may overlap and must not be summed as losses. Same validation for every claimant and amount. Idempotent transaction/reference, conflict on changed content, audited writes, owner/analyst write and viewer read. GET capped at 500 with truncation flag. No automatic fraud conclusion, fund action, bank integration or authenticated claimant identity. Migration 0024. Future stages: evidence requirements, contradiction analysis, review workflow, dossier and operational validation.

## V34.2
Versioned suggested evidence-kind matrix for all six dispute reasons. Same requirements regardless of claimant or amount. Distinguishes not recorded, unknown due to truncation, unsealed, integrity conflict and awaiting verification; no legal mandate or independent verification asserted. Other requires manual scope. Read-only tenant-scoped endpoint; no migration. Transaction-level evidence is not yet explicitly linked to individual claims, and no attestation evaluation is performed in this stage.

## V34.3
Read-only consolidated analysis reuses lifecycle, trust, reconciliation, declarations, requirements and corroboration engines. Shared bounded evidence set (500), declaration and global attestation caps (500 each), explicit truncation and non-atomic snapshot disclosure. Transaction context is not claim-specific proof. No fund action or independent identity verification. No migration.

## V34.4
Read-only deterministic suggested investigation tasks and topological parallel waves from consolidated analysis. Collection and integrity review precede source verification; truncated scope review precedes dependent tasks; human review follows all suggestions. No execution, persistence, external provider connection, duration estimate or fund action. Same rules across claimant and amount. No migration.

## V34.5
Persist one frozen suggested task plan per dispute, assign active tenant owner/analyst, require assignee and completed dependencies plus nonempty note for completion. Organization lock serializes writes, audit records each mutation. Truncated analysis blocks initialization. Completion is operator-reported, not proof. No automatic refresh, reopening, independent reviewer requirement, or fund action. Migration 0025.

## V34.6
Read-only membership-scoped dispute workspace with analysis, timeline, reconciliation, conflicts, suggested waves and persisted task progress. All-or-nothing detail display, generation guard, textContent, no-store and CSP. No UI mutations; task assignment/completion remain API-only. Queries are non-atomic and browser integration validation is deferred to V34.7. No migration.

## V34.7
PostgreSQL concurrent initialization and completion checks, browser integration and simulated 503 fail-closed check, 20 sequential authenticated analysis requests with measured p95/max, and nonempty dispute/workflow restore assertions. Smoke measurements are not a capacity benchmark. No migration. Atomic snapshot, claim-specific binding and workflow refresh remain open.

## V35.1
Read-only temporal review, sealed records only, explicit undated/excluded records, conservative unique-pair sequence checks suppressed for truncated samples, event-after-recording review signal. No assumed payment-before-delivery rule. Declared timestamps and seals do not prove truth; no fraud verdict or fund action. No migration.

## V35.2
Financial review separates completeness per category, excludes unsealed/mismatched evidence and repeated references from arithmetic, distinguishes absent from zero, and compares declared cents without thresholds. Amount declarations themselves are not sealed. No claim aggregation, allocation, settlement proof or funds action. No migration.

## V35.3
Same-organization cross-transaction evidence reuse review using exact declared digest and kind/reference matches, matching seals only. Bounded local and candidate queries, explicit truncation, no cross-tenant matching or fraud verdict. Shared documents may be legitimate. No migration or new index; candidate scan and worst-case response size need operational benchmarking.

## V35.4
Transaction-scoped source review aggregates existing cryptographic corroboration and operator-attributed declarations, preserving distinct meanings. Reports observed signed conflicts, same-key conflicts, shared keys, excluded attestations and party declaration conflicts. Bounded non-atomic reads; no majority verdict or independent identity claim. Aggregation tests mock corroboration; existing cryptographic tests remain in suite. No migration.

## V35.5
Manipulation review distinguishes record digest mismatch, malformed declared content digest, sealed reference/content divergence and missing seals. No original document inspection, external anchor, intent inference or funds action. Bounded tenant-scoped read-only endpoint. No migration.

## V35.6
Read-only contradiction workspace at /contradiction-workspace/ combines five scoped API reads with schema/transaction checks, generation guard and fail-closed rendering. No atomic snapshot, no summed risk score. Exact safe integer cents displayed without division. Dedicated browser/adversarial and load tests deferred to V35.7. No migration.

## V35.7
Cap cross-transaction reuse response at 1000 matches with explicit truncation. Add real Ed25519 source-review integration tests and browser checks for all five endpoint failures, mobile overflow and 20 sequential authenticated requests per engine. Synthetic small-fixture timings are not enterprise load certification. Database indexes, atomic snapshots and repeated controlled concurrent benchmarks remain pending.

## V36.1
Versioned read-only draft dossier combines claim metadata, existing dispute analysis and suggested gap plan derived from the same analysis object. Exact claim cents are decimal strings; nested legacy analysis amounts retain existing types. Explicitly excludes the five V35 contradiction engines until subsequent integration. Not persisted, signed, atomic or independently verified. No migration.

## V36.2
Draft dossier includes all five contradiction engines. Temporal, financial, source and manipulation reuse the bounded dispute-analysis inputs; reuse performs separate tenant-scoped queries. Financial review uses the general evidence sample and conservatively marks truncation. Coverage propagates truncation across engines. Suggested plan remains legacy dispute plan, explicitly not contradiction-specific. No atomic snapshot or migration.

## V36.3
Manifest from the same bounded analysis inputs records evidence, declarations and attestation references. Trace IDs hash engine schema, rule code and typed references, not proof of content or immutable version. External reuse references are engine-only, unresolved local references explicitly marked. Dossier-specific suggested tasks link signals and precede human review. Existing workflow unchanged. No migration; atomicity and persistence pending.

## V36.4
Append-only snapshot API captures versioned draft JSON with canonical SHA-256 payload digest and audit event. Organization write lock serializes cooperating writers on PostgreSQL; no claim of atomic MVCC snapshot. Monetary integer fields ending in _cents (including nested totals) become decimal strings in stored payload only. Detail fails closed on digest mismatch. No external anchor, signature, database-level immutability or retention policy. Migration 0026 required.

## V36.5
GET snapshot export/json/ or export/pdf/ returns a scoped, no-store attachment only after payload digest verification. JSON contains the canonical snapshot envelope; PDF is a confidential English draft rendering with page numbers and limitations, not a signed document. Full export is available to authorized organization members; no selective redaction, external anchor or PDF-byte signature. PDF layout and maximum-size performance require further validation.

## V36.6
Dossier workspace lists scoped transactions, disputes and versions; authorized owners/analysts capture with CSRF and explicit confirmation; integrity-matched historical detail enables PDF/JSON links. Text-only rendering and generation guards prevent stale display. No browser validation yet, no redaction or independent approval.

## V36.7
Browser smoke covers capture, historical selection, both exports, simulated integrity rejection, mobile width and sequential export latency. Additional tests cover viewer capture rejection, wrong transaction and a 100-record manifest PDF. These are bounded CI checks, not a controlled production benchmark or visual PDF inspection. Atomic MVCC consistency, privileged tampering, redaction and external anchoring remain open.

## V37.1
Institutional integration registry records owner-requested evidence scopes by institution type. Registration is not external authorization, identity verification or connectivity; effective scopes remain empty. No credentials, outbound requests or funds actions. Revocation is irreversible through this API, audited and tenant-scoped. Migration 0027 required.

## V37.2
Institutional evidence preview validates a strict versioned BRL envelope, exact decimal-string cents, UTC timestamps, requested scope and tenant transaction binding. The digest is deterministic and binds tenant, integration and transaction identifiers. Preview does not persist, authenticate the institution, enforce deduplication or grant authorization. Actual ingestion remains disabled until authenticated exchange is implemented.

## V37.3
Owner-pinned Ed25519 key; session-authenticated owner/analyst submits signed canonical envelope bound to organization, integration, transaction, timestamp and record. Five-minute freshness window; unique event per integration, exact retry idempotent within window, conflicts rejected. Receipts are quarantined, not commercial evidence. Key possession is not institutional identity or external authorization. No direct machine endpoint, key rotation, external trust or funds actions yet. Migration 0028 required.

## V37.4
Tenant-scoped verification request drafts bind integration, dispute and evidence. Candidate receipt linking checks scope, transaction, source reference, content hash, stored digest and Ed25519 signature. No external dispatch or authenticated request-response binding; candidate association is not independent verification. Migration 0029 required.
