from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence,EvidenceAttestation,PartyDeclaration
from .corroboration import corroborate
from .declarations import summarize_declarations

LIMIT=500

def source_review(items,rows,declarations,truncated=False):
    grouped=defaultdict(list)
    for row in rows:grouped[row.evidence_id].append(row)
    signals=[]
    summaries=[]
    for item in items:
        if not grouped[item.pk]:continue
        result=corroborate(item,grouped[item.pk],truncated)
        summaries.append(result)
        for condition,code in (
            (result["observed_conflict"],"signed_position_conflict"),
            (result["conflicting_key_groups"],"same_key_position_conflict"),
            (result["shared_key_groups"],"shared_key_review"),
            (result["excluded"],"excluded_attestation_review")):
            if condition:signals.append({"code":code,"evidence_id":str(item.pk)})
    for topic in summarize_declarations(declarations,truncated)["topics"]:
        relevant=[d for d in declarations if d.topic==topic["topic"] and d.position in ("affirm","deny")]
        if topic["cross_party_conflict"]:
            signals.append({"code":"cross_party_declaration_conflict","topic":topic["topic"],"declaration_ids":[str(d.pk) for d in relevant]})
        for party in topic["internal_conflict_parties"]:
            signals.append({"code":"internal_party_declaration_conflict","topic":topic["topic"],"party":party,"declaration_ids":[str(d.pk) for d in relevant if d.party==party]})
    return {"schema":"pixshield.source.review.v1","review_signals":signals,"attestation_summaries":summaries,
        "truncated":truncated,"snapshot_consistency":"not_atomic","independence_verified":False,
        "conclusion":"inconclusive","funds_action":"none",
        "disclaimer":"Signed positions concern evidence records; operator declarations concern attributed party statements. Neither proves identity or truth. No majority verdict."}

@never_cache
@require_GET
def sources(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if tx is None:return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=tx).select_related("commercial_transaction").order_by("created_at","id")[:LIMIT+1])
    rows=list(EvidenceAttestation.objects.filter(evidence_id__in=[i.pk for i in items[:LIMIT]]).select_related("key__source").order_by("created_at","id")[:LIMIT+1])
    declarations=list(PartyDeclaration.objects.filter(commercial_transaction=tx).order_by("created_at","id")[:LIMIT+1])
    return JsonResponse({"transaction_id":str(tx.pk),**source_review(items[:LIMIT],rows[:LIMIT],declarations[:LIMIT],any(len(x)>LIMIT for x in (items,rows,declarations)))})
