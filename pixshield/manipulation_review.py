import re
from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence
from .evidence_integrity import integrity_status

LIMIT=500
HEX=re.compile(r"[0-9a-f]{64}")

def manipulation_review(items,truncated=False):
    signals=[]
    gaps=[]
    groups=defaultdict(list)
    counts={"match":0,"mismatch":0,"unsealed":0}
    for item in items:
        pk=str(item.pk)
        status=integrity_status(item)
        counts[status]+=1
        if status=="mismatch":
            signals.append({"code":"record_integrity_mismatch","evidence_ids":[pk],"classification":"integrity_conflict"})
        elif status=="unsealed":
            gaps.append({"code":"missing_record_seal","evidence_ids":[pk]})
        if not HEX.fullmatch(item.content_sha256):
            signals.append({"code":"invalid_content_digest_format","evidence_ids":[pk],"classification":"record_format_conflict"})
            continue
        if status!="match":continue
        groups[(item.kind,item.source_reference)].append(item)
    for rows in groups.values():
        if len({i.content_sha256 for i in rows})>1:
            signals.append({"code":"reference_multiple_content_digests","evidence_ids":[str(i.pk) for i in rows],
                "classification":"declared_content_divergence"})
    return {"schema":"pixshield.manipulation.review.v1","review_signals":signals,"verification_gaps":gaps,
        "integrity_counts":counts,"truncated":truncated,"original_content_verified":False,
        "external_anchor_verified":False,"conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Record digest mismatch is not proof of intent. Different content digests may represent legitimate revisions. Original documents and external anchors are not verified."}

@never_cache
@require_GET
def manipulation(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if tx is None:return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=tx).select_related("commercial_transaction").order_by("created_at","id")[:LIMIT+1])
    return JsonResponse({"transaction_id":str(tx.pk),**manipulation_review(items[:LIMIT],len(items)>LIMIT)})
