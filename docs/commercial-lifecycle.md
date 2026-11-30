# V32.1 Commercial lifecycle reconstruction

GET /api/organizations/<org_id>/commercial-transactions/<transaction_id>/lifecycle/

Returns category-level summaries for order, payment, delivery, communication, refund, dispute and other. Each category distinguishes declared records, integrity conflicts, mixed records and missing records. On truncation, absent categories are unknown. Dates are asserted, not independently verified; earliest/latest are not a proof of actual sequence. Up to 500 records. No amount-dependent rules, no automatic legitimacy verdict, no migration.

Proposed V32 roadmap: structured reconstruction, commercial identifiers and relationships, partial fulfillment/refunds, party declarations, investigation workspace, operational validation. No bank integration or independent verification in V32.1.

## V32.2
Explicit directed declared links between evidence records: payment_for and delivery_for order, refund_for and dispute_for payment. Multiple links allowed, same transaction only, owner/analyst writes, viewer reads, idempotent creation and audit. Integrity mismatches reject creation and are flagged on reads. No external verification, no invoice entity or monetary allocation yet. Migration 0019 required. First 500 links with explicit truncation. Relationship rows themselves are not cryptographically sealed.

## V32.3
GET/POST reconciliation/ stores one declared amount per payment, delivery, refund or dispute evidence. Integer cents; delivery amount is declared monetary value, not quantity. Identical retry is idempotent; changed amount conflicts. Duplicate category/reference, missing amounts, integrity mismatches or truncation suppress net arithmetic and review signals. Totals are partial declared observations, not confirmed balances; even arithmetic_available does not prove completeness of real events. Amount declarations are audited but not cryptographically sealed. No per-payment allocation or automatic money movement. Migration 0020 required.

## V32.4
GET/POST declarations/ records operator-attributed buyer/seller positions on five structured topics. Both parties use identical affirm/deny/unknown options. Detects cross-party and internal contradictions without a verdict; agreement is not independent confirmation. References are idempotent, changes conflict, writes audited. First 500 records, explicit truncation. No direct buyer portal, party authentication, evidence attachments or cryptographic seal for declarations. Migration 0021 required.

## V32.5
Read-only commercial workspace at /commercial/ with membership-scoped organization and transaction selectors and six API panels. Clears stale data on selection changes and fails closed on request errors. Independent requests are not an atomic snapshot. No write forms, no browser-specific test yet, no migration. Transaction selector limited to latest 100. Unsafe JS integer values are not formatted as money.

## V32.6
Adds cross-panel adversarial tests, real Chromium commercial workflow with authenticated API fixture creation and fail-closed simulated 503, and restore counts for relationship, amount and declaration tables. No migration. No claim of production throughput, atomic snapshots, independent verification or dedicated concurrent commercial load testing.
