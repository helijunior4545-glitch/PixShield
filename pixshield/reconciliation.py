import uuid
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error
from .tenant import body
from .models import CommercialTransaction,TransactionEvidence,EvidenceAmount,Organization,AuditEvent
from .evidence_integrity import integrity_status

KINDS=("payment","delivery","refund","dispute")

@never_cache
@require_http_methods(["GET","POST"])
def reconciliation(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if row is None:
        return error("Transaction not found",404)
    qs=TransactionEvidence.objects.filter(commercial_transaction=row,kind__in=KINDS)
    if request.method=="POST":
        try:
            data=body(request)
            if set(data)!={"evidence_id","amount_cents"}:
                raise ValueError()
            pk=uuid.UUID(data["evidence_id"])
            amount=data["amount_cents"]
            if type(amount) is not int or not 1<=amount<=2**63-1:
                raise ValueError()
        except (ValueError,TypeError,AttributeError,RecursionError):
            return error("Invalid amount declaration",400)
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=org_id)
            denied=access(request,org_id)
            if denied is not None:
                return denied
            item=qs.filter(pk=pk).select_related("commercial_transaction").first()
            if item is None:
                return error("Evidence not found",404)
            if integrity_status(item)=="mismatch":
                return error("Evidence integrity conflict",409)
            entry,created=EvidenceAmount.objects.get_or_create(evidence=item,defaults={"amount_cents":amount,"actor":request.user})
            if entry.amount_cents!=amount:
                return error("Amount declaration conflict",409)
            if created:
                AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="evidence.amount",target=str(pk))
            return JsonResponse({"evidence_id":str(pk),"amount_cents":amount,"verification":"unverified"},status=201 if created else 200)
    items=list(qs.select_related("commercial_transaction","evidenceamount").order_by("created_at","id")[:501])
    truncated=len(items)>500
    return JsonResponse(reconcile(row,items[:500],truncated))

def reconcile(row,items,truncated=False):
    totals={kind:0 for kind in KINDS}
    missing=[]
    conflicts=[]
    seen=set()
    duplicates=[]
    for item in items[:500]:
        if integrity_status(item)=="mismatch":
            conflicts.append(str(item.pk))
            continue
        entry=getattr(item,"evidenceamount",None)
        if entry is None:
            missing.append(str(item.pk))
            continue
        key=(item.kind,item.source_reference)
        if key in seen:
            duplicates.append(str(item.pk))
            continue
        seen.add(key)
        totals[item.kind]+=entry.amount_cents
    complete=not (truncated or missing or conflicts or duplicates)
    signals=[]
    if complete:
        if totals["payment"]>row.amount_cents:signals.append("declared_payment_exceeds_order")
        if totals["refund"]>totals["payment"]:signals.append("declared_refund_exceeds_payment")
        if totals["delivery"]>row.amount_cents:signals.append("declared_delivery_exceeds_order")
        if totals["dispute"]>totals["payment"]:signals.append("declared_dispute_exceeds_payment")
    return {"transaction_id":str(row.pk),"order_amount_cents":row.amount_cents,"declared_totals_cents":totals,
        "missing_amount_ids":missing,"integrity_conflict_ids":conflicts,"duplicate_reference_ids":duplicates,"truncated":truncated,
        "arithmetic_available":complete,"review_signals":signals,
        "declared_net_payment_cents":totals["payment"]-totals["refund"] if complete else None,
        "conclusion":"inconclusive","disclaimer":"Valores declarados, não liquidação confirmada. Totais podem omitir eventos e não autorizam retenção ou devolução."}
