from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import FinancialDispute,TransactionEvidence,PartyDeclaration,EvidenceAttestation
from .dispute_requirements import requirements
from .lifecycle import reconstruct
from .evidence_trust import classify
from .reconciliation import reconcile,KINDS
from .declarations import summarize_declarations
from .corroboration import corroborate

@never_cache
@require_GET
def dispute_analysis(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    dispute=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).select_related("commercial_transaction").first()
    if dispute is None:return error("Contestação não encontrada",404)
    return JsonResponse(build_analysis(dispute))

def build_analysis(dispute,include_contradictions=False):
    tx=dispute.commercial_transaction
    items=list(TransactionEvidence.objects.filter(commercial_transaction=tx).select_related("commercial_transaction","evidenceamount").order_by("created_at","id")[:501])
    truncated=len(items)>500
    items=items[:500]
    declarations=list(PartyDeclaration.objects.filter(commercial_transaction=tx).order_by("created_at","id")[:501])
    rows=list(EvidenceAttestation.objects.filter(evidence_id__in=[i.pk for i in items]).select_related("key__source").order_by("created_at","id")[:501])
    attestation_truncated=len(rows)>500
    grouped=defaultdict(list)
    for row in rows[:500]:grouped[row.evidence_id].append(row)
    dated=sorted((i for i in items if i.occurred_at is not None),key=lambda i:(i.occurred_at,i.created_at,i.pk))
    undated=[i for i in items if i.occurred_at is None]
    def event(i):
        return {"id":str(i.pk),"kind":i.kind,"occurred_at":i.occurred_at,"recorded_at":i.created_at,"integrity":classify(i)["integrity"]}
    result={"schema":"pixshield.dispute.analysis.v1","dispute_id":str(dispute.pk),"transaction_id":str(tx.pk),
        "requirements":requirements(dispute.reason,items,truncated),
        "lifecycle":reconstruct(items,truncated),
        "timeline":{"dated":[event(i) for i in dated],"undated":[event(i) for i in undated],"truncated":truncated},
        "trust":[classify(i) for i in items],
        "reconciliation":reconcile(tx,[i for i in items if i.kind in KINDS],truncated),
        "declarations":summarize_declarations(declarations[:500],len(declarations)>500),
        "corroboration":[corroborate(i,grouped[i.pk],attestation_truncated) for i in items],
        "truncated":truncated or len(declarations)>500 or attestation_truncated,
        "snapshot_consistency":"not_atomic","evidence_scope":"transaction_context_not_claim_binding",
        "conclusion":"inconclusive","funds_action":"none"}

    if include_contradictions:
        from .temporal_review import temporal_review
        from .financial_review import financial_review
        from .evidence_reuse import build_reuse
        from .source_review import source_review
        from .manipulation_review import manipulation_review
        from .dossier_trace import manifest
        result["manifest"]=manifest(items,declarations[:500],rows[:500])
        result["contradictions"]={
            "temporal":temporal_review(items,truncated),
            "financial":financial_review(tx,items,truncated),
            "reuse":build_reuse(tx),
            "source":source_review(items,rows[:500],declarations[:500],result["truncated"]),
            "manipulation":manipulation_review(items,truncated)}
    return result
