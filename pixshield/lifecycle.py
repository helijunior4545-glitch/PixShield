from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error,KINDS
from .models import CommercialTransaction,TransactionEvidence
from .evidence_trust import classify

def reconstruct(items,truncated=False):
    groups=defaultdict(list)
    for item in items:
        groups[item.kind].append((item,classify(item)))
    stages=[]
    for kind in KINDS:
        records=groups[kind]
        usable=[(item,trust) for item,trust in records if trust["integrity"]!="mismatch"]
        dates=[item.occurred_at for item,trust in usable if item.occurred_at is not None]
        conflicts=len(records)-len(usable)
        status=("declared_with_conflict" if conflicts else "declared") if usable else ("integrity_conflict" if conflicts else ("unknown" if truncated else "not_recorded"))
        stages.append({"kind":kind,"status":status,"record_count":len(records),
            "usable_count":len(usable),"integrity_conflict_count":conflicts,
            "undated_count":len(usable)-len(dates),"first_declared_at":min(dates) if dates else None,
            "last_declared_at":max(dates) if dates else None,
            "evidence_ids":[str(item.pk) for item,trust in records],
            "independently_verified":False})
    return {"stages":stages,"truncated":truncated,"record_count":len(items),
        "conclusion":"inconclusive","disclaimer":"Etapas representam registros declarados, não fatos comprovados. Ausência de registro não significa ausência de evento."}

@never_cache
@require_http_methods(["GET"])
def lifecycle(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if row is None:
        return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=row).select_related("commercial_transaction").order_by("created_at","id")[:501])
    return JsonResponse({"transaction_id":str(row.pk),"reference":row.reference,"amount_cents":row.amount_cents,**reconstruct(items[:500],len(items)>500)})
