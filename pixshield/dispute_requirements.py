from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import FinancialDispute,TransactionEvidence
from .evidence_integrity import integrity_status
from .verification_sources import METHODS

VERSION="pixshield.dispute.requirements.v1"
# Investigative starting points, not statutory requirements or proof of fraud.
MATRIX={
    "unauthorized_payment":("payment","order","communication"),
    "non_delivery":("order","payment","delivery","communication"),
    "payment_disputed":("order","payment","communication"),
    "refund_disputed":("payment","refund","communication"),
    "terms_disputed":("order","communication","payment"),
    "other":("payment","communication"),
}

def requirements(reason,items,truncated=False):
    result=[]
    for kind in MATRIX.get(reason,()):
        records=[{"id":str(item.pk),"integrity":integrity_status(item)} for item in items if item.kind==kind]
        counts={s:sum(row["integrity"]==s for row in records) for s in ("match","unsealed","mismatch")}
        status=("integrity_review" if counts["mismatch"] else "awaiting_verification" if counts["match"] else "unsealed_review" if counts["unsealed"] else "unknown" if truncated else "not_recorded")
        result.append({"kind":kind,"status":status,"records":records,"integrity_counts":counts,
            "candidate_source_types":list(METHODS.get(kind,())),"independently_verified":False})
    return {"matrix_version":VERSION,"reason":reason,"requirements":result,"truncated":truncated,
        "manual_scope_required":reason not in MATRIX or reason=="other","conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Requisitos investigativos sugeridos, não exigências legais. Ausência não prova fraude; integridade não prova veracidade."}

@never_cache
@require_GET
def dispute_requirements(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    dispute=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).first()
    if dispute is None:return error("Contestação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction_id=transaction_id).select_related("commercial_transaction").order_by("created_at","id")[:501])
    return JsonResponse({"dispute_id":str(dispute.pk),**requirements(dispute.reason,items[:500],len(items)>500)})
