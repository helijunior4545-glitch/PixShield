from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import FinancialDispute
from .dispute_analysis import build_analysis
from .dispute_gaps import plan
from .dossier_trace import trace,extend_plan

def build_dossier(dispute):
    analysis=build_analysis(dispute,include_contradictions=True)
    contradictions=analysis.pop("contradictions")
    incomplete=analysis["truncated"] or any(v["truncated"] for v in contradictions.values())
    manifest=analysis.pop("manifest")
    signals=trace(contradictions,manifest)
    suggested=extend_plan(plan(analysis),signals,incomplete)
    tx=dispute.commercial_transaction
    return {"schema":"pixshield.investigation.dossier.v1",
        "organization_id":str(tx.organization_id),"transaction_id":str(tx.pk),"dispute_id":str(dispute.pk),
        "claim":{"reference":dispute.reference,"claimant":dispute.claimant,"reason":dispute.reason,
            "amount_cents":str(dispute.amount_cents),"order_amount_cents":str(tx.amount_cents),
            "registered_at":dispute.created_at,"identity_verified":False},
        "analysis":analysis,"contradictions":contradictions,"manifest":manifest,"traceability":signals,"suggested_plan":suggested,
        "coverage":{"contradiction_engines_included":True,"truncated":incomplete,"contradiction_plan_included":True,
            "snapshot_consistency":"not_atomic","evidence_scope":"transaction_context_not_claim_binding"},
        "status":"draft","persisted":False,"signed":False,"conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Draft investigation dossier, not a bank decision, authenticated claim or proof of fraud."}

@never_cache
@require_GET
def dossier(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    dispute=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).select_related("commercial_transaction").first()
    if dispute is None:return error("Contestação não encontrada",404)
    return JsonResponse(build_dossier(dispute))
