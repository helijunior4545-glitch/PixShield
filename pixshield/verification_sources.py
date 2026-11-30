from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .commercial import access
from .models import TransactionEvidence
from .evidence_integrity import integrity_status

# Capability definitions, not configured or trusted providers.
METHODS={
    "order":("merchant_order_system","fiscal_document"),
    "payment":("payment_provider","bank_record"),
    "delivery":("carrier_record","recipient_confirmation"),
    "communication":("communication_provider",),
    "refund":("payment_provider","bank_record"),
    "dispute":("financial_institution",),
    "other":(),
}

def verification_plan(item):
    integrity=integrity_status(item)
    return {"evidence_id":str(item.pk),"kind":item.kind,"integrity":integrity,
        "candidate_source_types":list(METHODS.get(item.kind,())),
        "status":"integrity_conflict" if integrity=="mismatch" else "awaiting_independent_source",
        "source_authenticated":False,"independently_verified":False,
        "required_checks":["source_identity","authorization","transaction_binding","content_binding","freshness","independence"]}

@never_cache
@require_GET
def verification_sources(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    from .models import CommercialTransaction
    if not CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).exists():
        return JsonResponse({"error":"Transação não encontrada"},status=404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction_id=transaction_id).order_by("created_at","id")[:501])
    return JsonResponse({"plans":[verification_plan(i) for i in items[:500]],"truncated":len(items)>500,
        "conclusion":"inconclusive","disclaimer":"Fontes candidatas não são provedores conectados nem confirmação independente. Nenhuma consulta externa realizada."})
