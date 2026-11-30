"""Recompute signatures and compare canonical fixture fingerprints before/after restore."""
import hashlib
import json
from pixshield.models import TransactionEvidence,EvidenceAttestation
from pixshield.evidence_integrity import integrity_status
from pixshield.attestation_records import signed_payload
from pixshield.attestation import signature_matches
from pixshield.corroboration import corroborate

def require(condition,message):
    if not condition:
        raise RuntimeError(message)

e=TransactionEvidence.objects.select_related("commercial_transaction").get(commercial_transaction__reference="recovery-fixture")
require(integrity_status(e)=="match","Evidence seal mismatch")
rows=list(EvidenceAttestation.objects.filter(evidence=e).select_related("key__source").order_by("id"))
require(len(rows)==2,"Expected two nonempty attestation fixtures")
fingerprints=[]
for row in rows:
    source=row.key.source
    require(source.organization_id==e.commercial_transaction.organization_id,"Tenant mismatch")
    require(row.record_sha256==e.record_sha256,"Evidence binding mismatch")
    payload=signed_payload(source,e,row.position,row.nonce,row.issued_at)
    require(signature_matches(row.key.public_key,row.signature,payload),"Invalid restored signature")
    fingerprints.append({"id":row.pk,"key_id":row.key_id,"source_id":str(source.pk),"public_key":row.key.public_key,"signature":row.signature,"payload_sha256":hashlib.sha256(payload).hexdigest()})
result=corroborate(e,rows)
require(result["valid_key_groups"]==2 and result["positions"]=={"confirm":1,"contradict":1,"unknown":0} and result["pattern"]=="conflicting" and not result["excluded"] and not result["independently_verified"] and result["conclusion"]=="inconclusive","Unexpected corroboration")
digest=hashlib.sha256(json.dumps(fingerprints,sort_keys=True,separators=(",",":")).encode()).hexdigest()
print("RECOVERY_ATTESTATIONS signatures=2 valid=2 pattern=conflicting fingerprint="+digest)
