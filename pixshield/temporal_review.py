from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence
from .evidence_integrity import integrity_status,timestamp

RULES=(("order","payment"),("order","delivery"),("payment","refund"),("payment","dispute"))

def temporal_review(items,truncated=False):
    groups=defaultdict(list)
    excluded=[]
    undated=[]
    signals=[]
    for item in items:
        integrity=integrity_status(item)
        if integrity!="match":
            excluded.append({"id":str(item.pk),"reason":integrity})
            continue
        if item.occurred_at is None:
            undated.append(str(item.pk))
            continue
        groups[item.kind].append(item)
        if item.occurred_at>item.created_at:
            signals.append({"code":"declared_event_after_recording","evidence_ids":[str(item.pk)],
                "declared_at":timestamp(item.occurred_at),"recorded_at":timestamp(item.created_at)})
    comparisons=[]
    for first,second in RULES:
        left,right=groups[first],groups[second]
        status="incomplete" if truncated else "missing_dated_records" if not left or not right else "ambiguous" if len(left)!=1 or len(right)!=1 else "compared"
        comparisons.append({"categories":[first,second],"status":status})
        if status=="compared" and left[0].occurred_at>right[0].occurred_at:
            signals.append({"code":"declared_sequence_review","categories":[first,second],
                "evidence_ids":[str(left[0].pk),str(right[0].pk)],
                "declared_times":[timestamp(left[0].occurred_at),timestamp(right[0].occurred_at)]})
    return {"schema":"pixshield.temporal.review.v1","review_signals":signals,"comparisons":comparisons,
        "excluded":excluded,"undated_ids":undated,"truncated":truncated,
        "conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Declared timestamps are not independently verified. Sequence exceptions may be legitimate. No signal proves fraud."}

@never_cache
@require_GET
def temporal(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if tx is None:return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=tx).select_related("commercial_transaction").order_by("created_at","id")[:501])
    return JsonResponse({"transaction_id":str(tx.pk),**temporal_review(items[:500],len(items)>500)})
