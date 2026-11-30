from collections import defaultdict
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence
from .evidence_integrity import integrity_status

LIMIT=500
MATCH_LIMIT=1000

@never_cache
@require_GET
def reuse(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if tx is None:return error("Transação não encontrada",404)
    return JsonResponse(build_reuse(tx))

def build_reuse(tx):
    qs=TransactionEvidence.objects.filter(commercial_transaction__organization_id=tx.organization_id).select_related("commercial_transaction")
    local=list(qs.filter(commercial_transaction=tx).order_by("created_at","id")[:LIMIT+1])
    valid=[i for i in local[:LIMIT] if integrity_status(i)=="match"]
    excluded=[str(i.pk) for i in local[:LIMIT] if integrity_status(i)!="match"]
    hashes={i.content_sha256 for i in valid}
    refs={i.source_reference for i in valid}
    candidates=list(qs.exclude(commercial_transaction=tx).filter(Q(content_sha256__in=hashes)|Q(source_reference__in=refs)).order_by("created_at","id")[:LIMIT+1])
    by_hash=defaultdict(list)
    by_ref=defaultdict(list)
    for i in candidates[:LIMIT]:
        if integrity_status(i)!="match":
            excluded.append(str(i.pk))
            continue
        by_hash[i.content_sha256].append(i)
        by_ref[(i.kind,i.source_reference)].append(i)
    signals=[]
    remaining=MATCH_LIMIT
    match_truncated=False
    for i in valid:
        matches={}
        for code,rows in (("same_content_digest",by_hash[i.content_sha256]),("same_kind_reference",by_ref[(i.kind,i.source_reference)])):
            for other in rows:
                key=str(other.pk)
                if key not in matches:
                    matches[key]={"evidence_id":key,"transaction_id":str(other.commercial_transaction_id),"match_types":[]}
                matches[key]["match_types"].append(code)
        if matches:
            if len(matches)>remaining:match_truncated=True
            selected=list(matches.values())[:remaining]
            if selected:signals.append({"evidence_id":str(i.pk),"matches":selected})
            remaining-=len(selected)
            if match_truncated:break
    return {"schema":"pixshield.evidence.reuse.v1","transaction_id":str(tx.pk),"review_signals":signals,
        "excluded_ids":excluded,"truncated":len(local)>LIMIT or len(candidates)>LIMIT or match_truncated,"match_limit":MATCH_LIMIT,
        "scope":"same_organization_other_transactions","conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Matching declared digests or references may reflect legitimate shared documents. Seals do not authenticate original content or prove fraud."}
