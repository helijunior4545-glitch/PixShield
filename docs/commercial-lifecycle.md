# V32.1 Commercial lifecycle reconstruction

GET /api/organizations/<org_id>/commercial-transactions/<transaction_id>/lifecycle/

Returns category-level summaries for order, payment, delivery, communication, refund, dispute and other. Each category distinguishes declared records, integrity conflicts, mixed records and missing records. On truncation, absent categories are unknown. Dates are asserted, not independently verified; earliest/latest are not a proof of actual sequence. Up to 500 records. No amount-dependent rules, no automatic legitimacy verdict, no migration.

Proposed V32 roadmap: structured reconstruction, commercial identifiers and relationships, partial fulfillment/refunds, party declarations, investigation workspace, operational validation. No bank integration or independent verification in V32.1.

## V32.2
Explicit directed declared links between evidence records: payment_for and delivery_for order, refund_for and dispute_for payment. Multiple links allowed, same transaction only, owner/analyst writes, viewer reads, idempotent creation and audit. Integrity mismatches reject creation and are flagged on reads. No external verification, no invoice entity or monetary allocation yet. Migration 0019 required. First 500 links with explicit truncation. Relationship rows themselves are not cryptographically sealed.
