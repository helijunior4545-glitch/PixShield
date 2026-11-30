from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .commercial import access,error
from .models import CommercialTransaction,TransactionEvidence
from .evidence_integrity import integrity_status
from .reconciliation import KINDS

def financial_review(tx,items,truncated=False):
    groups=defaultdict(list)
    blocked=defaultdict(list)
    references=defaultdict(list)
    signals=[]
    for item in items:
        if item.kind not in KINDS:continue
        key=(item.kind,item.source_reference)
        references[key].append(item)
        status=integrity_status(item)
        entry=getattr(item,"evidenceamount",None)
        reason=status if status!="match" else "missing_amount" if entry is None else "invalid_amount" if entry.amount_cents<=0 else None
        if reason:
            blocked[item.kind].append({"id":str(item.pk),"reason":reason})
        else:
            groups[item.kind].append((item,entry.amount_cents))
    for (kind,ref),rows in references.items():
        if len(rows)>1:
            ids=[str(i.pk) for i in rows]
            blocked[kind].extend({"id":i,"reason":"repeated_reference"} for i in ids)
            signals.append({"code":"repeated_reference_review","kind":kind,"evidence_ids":ids})
    totals={}
    for kind in KINDS:
        rows=groups[kind]
        totals[kind]={"status":"incomplete" if truncated or blocked[kind] else "not_recorded" if not rows else "available",
            "declared_cents":sum(v for _,v in rows) if rows and not truncated and not blocked[kind] else None,
            "evidence_ids":[str(i.pk) for i,_ in rows],"exclusions":blocked[kind]}
    def compare(code,left,right,kinds):
        if left is not None and right is not None and left>right:
            signals.append({"code":code,"difference_cents":left-right,"evidence_ids":[i for k in kinds for i in totals[k]["evidence_ids"]]})
    p,r,d,c=(totals[k]["declared_cents"] for k in KINDS)
    compare("declared_payment_exceeds_order",p,tx.amount_cents,["payment"])
    compare("declared_delivery_exceeds_order",r,tx.amount_cents,["delivery"])
    compare("declared_refund_exceeds_payment",d,p,["refund","payment"])
    compare("declared_dispute_exceeds_payment",c,p,["dispute","payment"])
    return {"schema":"pixshield.financial.review.v1","transaction_id":str(tx.pk),"order_amount_cents":tx.amount_cents,
        "categories":totals,"review_signals":signals,"truncated":truncated,"amount_integrity":"not_sealed",
        "conclusion":"inconclusive","funds_action":"none","disclaimer":"Declared amounts only. Evidence seals do not bind amount declarations. Repeated references may be legitimate; missing categories are not zero."}

@never_cache
@require_GET
def financial(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if tx is None:return error("Transação não encontrada",404)
    items=list(TransactionEvidence.objects.filter(commercial_transaction=tx,kind__in=KINDS).select_related("commercial_transaction","evidenceamount").order_by("created_at","id")[:501])
    return JsonResponse(financial_review(tx,items[:500],len(items)>500))
