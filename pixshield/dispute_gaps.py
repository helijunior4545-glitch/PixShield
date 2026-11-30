from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import FinancialDispute
from .dispute_analysis import build_analysis

def plan(analysis):
    tasks=[]
    def add(code,action,reason,targets=(),sources=(),depends=()):
        tasks.append({"id":code,"action":action,"reason":reason,"targets":list(targets),
            "candidate_source_types":list(sources),"depends_on":list(depends),"status":"suggested"})
    if analysis["truncated"]:
        add("expand_scope","review_full_scope","bounded_query_incomplete")
    scope=("expand_scope",) if analysis["truncated"] else ()
    if analysis["requirements"]["manual_scope_required"]:
        add("manual_scope","define_scope","reason_requires_manual_scope",depends=scope)
    for req in analysis["requirements"]["requirements"]:
        kind=req["kind"]
        ids=[r["id"] for r in req["records"]]
        sources=req["candidate_source_types"]
        deps=list(scope)
        if req["status"] in ("not_recorded","unknown"):
            code="collect:"+kind
            add(code,"locate_evidence","category_not_recorded" if req["status"]=="not_recorded" else "category_unknown",sources=sources,depends=deps)
            deps.append(code)
        for status,action in [("mismatch","review_integrity"),("unsealed","review_unsealed")]:
            affected=[r["id"] for r in req["records"] if r["integrity"]==status]
            if affected:
                code=action+":"+kind
                add(code,action,status,affected,sources,scope)
                deps.append(code)
        add("verify:"+kind,"verify_source_and_binding","independent_confirmation_not_established",ids,sources,deps)
    for topic in analysis["declarations"]["topics"]:
        if topic["cross_party_conflict"] or topic["internal_conflict_parties"]:
            add("declaration:"+topic["topic"],"clarify_declarations","observed_declaration_conflict",depends=scope)
    rec=analysis["reconciliation"]
    if not rec["arithmetic_available"] or rec["review_signals"]:
        add("reconcile","review_declared_amounts","arithmetic_incomplete_or_review_signal",
            rec["missing_amount_ids"]+rec["integrity_conflict_ids"]+rec["duplicate_reference_ids"],depends=scope)
    for row in analysis["corroboration"]:
        if row["observed_conflict"] or row["excluded"]:
            add("attestation:"+row["evidence_id"],"review_attestations","conflict_or_excluded_attestation",[row["evidence_id"]],depends=scope)
    add("claim_binding","review_claim_binding","transaction_context_not_claim_specific",depends=scope)
    add("human_review","review_investigation","human_assessment_required",depends=[t["id"] for t in tasks])
    levels={}
    for task in tasks:
        levels[task["id"]]=1+max((levels[d] for d in task["depends_on"]),default=-1)
    waves=[[t["id"] for t in tasks if levels[t["id"]]==n] for n in range(max(levels.values())+1)]
    return {"schema":"pixshield.dispute.gaps.v1","tasks":tasks,"parallel_waves":waves,
        "truncated":analysis["truncated"],"snapshot_consistency":analysis["snapshot_consistency"],
        "execution":"not_started","conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Suggested dependency waves, not executed checks or time guarantees. Candidate sources are not connected providers."}

@never_cache
@require_GET
def dispute_gaps(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    dispute=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).select_related("commercial_transaction").first()
    if dispute is None:return error("Contestação não encontrada",404)
    return JsonResponse({"dispute_id":str(dispute.pk),**plan(build_analysis(dispute))})
