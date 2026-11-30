from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import TransactionEvidence,EvidenceAttestation
from .attestation import signature_matches
from .attestation_records import signed_payload
from .evidence_integrity import integrity_status

def corroborate(item,rows,truncated=False):
    groups=defaultdict(set)
    sources=defaultdict(set)
    excluded=defaultdict(int)
    for row in rows:
        key=row.key
        source=key.source
        if source.organization_id!=item.commercial_transaction.organization_id:
            excluded["foreign_source"]+=1
        elif source.revoked_at:
            excluded["revoked_source"]+=1
        elif item.kind not in source.evidence_kinds:
            excluded["scope_conflict"]+=1
        elif integrity_status(item)!="match" or row.record_sha256!=item.record_sha256:
            excluded["integrity_conflict"]+=1
        elif row.position not in ("confirm","contradict","unknown") or not signature_matches(key.public_key,row.signature,signed_payload(source,item,row.position,row.nonce,row.issued_at)):
            excluded["invalid_signature"]+=1
        else:
            groups[key.public_key].add(row.position)
            sources[key.public_key].add(str(source.pk))
    positions=set().union(*groups.values()) if groups else set()
    conflict="confirm" in positions and "contradict" in positions
    shared=sum(len(v)>1 for v in sources.values())
    return {"evidence_id":str(item.pk),"valid_key_groups":len(groups),
        "registered_sources":len(set().union(*sources.values())) if sources else 0,
        "shared_key_groups":shared,"excluded":dict(excluded),"truncated":truncated,
        "positions":{p:sum(p in v for v in groups.values()) for p in ("confirm","contradict","unknown")},
        "conflicting_key_groups":sum("confirm" in v and "contradict" in v for v in groups.values()),
        "observed_conflict":conflict,
        "pattern":"conflicting" if conflict else "incomplete" if truncated else "aligned_confirmations" if len(groups)>=2 and positions=={"confirm"} else "aligned_contradictions" if len(groups)>=2 and positions=={"contradict"} else "insufficient",
        "independence_verified":False,"independently_verified":False,"conclusion":"inconclusive",
        "disclaimer":"Distinct registered keys do not establish independent institutional identities or truth."}

@never_cache
@require_GET
def corroboration(request,org_id,transaction_id,evidence_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    item=TransactionEvidence.objects.filter(pk=evidence_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).select_related("commercial_transaction").first()
    if item is None:return error("Evidência não encontrada",404)
    rows=list(EvidenceAttestation.objects.filter(evidence=item).select_related("key__source").order_by("created_at","id")[:501])
    return JsonResponse(corroborate(item,rows[:500],len(rows)>500))
