import hashlib
import hmac
import json
from datetime import timezone

def timestamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds") if value is not None else None

def record_digest(item):
    record={"schema":"pixshield.evidence.v1","id":str(item.pk),
        "transaction_id":str(item.commercial_transaction_id),
        "organization_id":str(item.commercial_transaction.organization_id),
        "actor_id":str(item.actor_id),"kind":item.kind,
        "source_reference":item.source_reference,"content_sha256":item.content_sha256,
        "occurred_at":timestamp(item.occurred_at),"recorded_at":timestamp(item.created_at)}
    if item.credential_id is not None or item.ingestion_id is not None:
        record.update(schema="pixshield.evidence.v2",credential_id=str(item.credential_id),ingestion_id=item.ingestion_id)
    return hashlib.sha256(json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()

def integrity_status(item):
    if not item.record_sha256:
        return "unsealed"
    return "match" if hmac.compare_digest(item.record_sha256,record_digest(item)) else "mismatch"
