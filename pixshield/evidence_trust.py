from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence
from .evidence_integrity import integrity_status

def classify(item):
    integrity=integrity_status(item)
    return {"id":str(item.pk),"kind":item.kind,"integrity":integrity,
        "origin":("recorded_credential" if item.credential_id else "recorded_submitter") if integrity=="match" else "unconfirmed",
        "source_authentication":"not_verified",
        "independent_confirmation":"not_verified",
        "trust":"integrity_conflict" if integrity=="mismatch" else "declared",
        "eligible_for_verified_conclusion":False}

@never_cache
@require_http_methods(["GET"])
def trust(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if row is None:
        return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=row).select_related("commercial_transaction").order_by("created_at","id")[:501])
    records=[classify(item) for item in items[:500]]
    counts={key:sum(r["integrity"]==key for r in records) for key in ("match","mismatch","unsealed")}
    return JsonResponse({"transaction_id":str(row.pk),"records":records,"integrity_counts":counts,
        "truncated":len(items)>500,"conclusion":"inconclusive",
        "disclaimer":"Sessão autenticada identifica a conta que registrou a declaração, não a fonte original. Hash correspondente não confirma autenticidade ou veracidade."})
