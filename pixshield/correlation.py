from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence
from .evidence_integrity import integrity_status

@never_cache
@require_http_methods(["GET"])
def correlation(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if row is None:
        return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=row).select_related("commercial_transaction").order_by("created_at","id")[:501])
    truncated=len(items)>500
    categories=defaultdict(list)
    references=defaultdict(list)
    conflicts=[]
    for item in items[:500]:
        status=integrity_status(item)
        if status=="mismatch":
            conflicts.append({"code":"record_integrity_mismatch","evidence_ids":[str(item.pk)]})
            continue
        categories[item.kind].append(item)
        references[(item.kind,item.source_reference)].append(item)
    for group in references.values():
        if len({i.content_sha256 for i in group})>1:
            conflicts.append({"code":"reference_multiple_hashes","evidence_ids":[str(i.pk) for i in group]})
    for first,second in (("order","payment"),("order","delivery"),("payment","refund"),("payment","dispute")):
        left=[i for i in categories[first] if i.occurred_at is not None]
        right=[i for i in categories[second] if i.occurred_at is not None]
        if len(left)==len(right)==1 and left[0].occurred_at>right[0].occurred_at:
            conflicts.append({"code":"declared_sequence_review","categories":[first,second],"evidence_ids":[str(left[0].pk),str(right[0].pk)]})
    return JsonResponse({"transaction_id":str(row.pk),"groups":[{"kind":kind,"evidence_ids":[str(i.pk) for i in group]} for kind,group in sorted(categories.items()) if group],
        "review_signals":conflicts,"missing_categories":None if truncated else [k for k in ("order","payment","delivery") if not categories[k]],
        "truncated":truncated,"conclusion":"inconclusive",
        "disclaimer":"Associações são declarações vinculadas à mesma transação, não confirmação independente. Sinais exigem revisão e não comprovam fraude."})
