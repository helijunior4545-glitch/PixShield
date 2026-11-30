from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error,identifier
from .tenant import body
from .models import CommercialTransaction,FinancialDispute,Organization,AuditEvent

CLAIMANTS=("buyer","seller","unknown")
REASONS=("unauthorized_payment","non_delivery","payment_disputed","refund_disputed","terms_disputed","other")

def serialize(row):
    return {"id":str(row.pk),"reference":row.reference,"claimant":row.claimant,"reason":row.reason,
        "amount_cents":row.amount_cents,"created_at":row.created_at,"claimant_identity":"unverified",
        "attribution":"operator_recorded","status":"registered","conclusion":"inconclusive","funds_action":"none"}

@never_cache
@require_http_methods(["GET","POST"])
def disputes(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if tx is None:return error("Transação não encontrada",404)
    if request.method=="GET":
        rows=list(FinancialDispute.objects.filter(commercial_transaction=tx).order_by("created_at","id")[:501])
        return JsonResponse({"disputes":[serialize(row) for row in rows[:500]],"truncated":len(rows)>500,
            "disclaimer":"Alegações registradas, não decisões bancárias ou comprovação de fraude."})
    try:
        data=body(request)
        if set(data)!={"reference","claimant","reason","amount_cents"}:raise ValueError()
        ref=identifier(data["reference"],120)
        claimant,reason,amount=data["claimant"],data["reason"],data["amount_cents"]
        if claimant not in CLAIMANTS or reason not in REASONS or type(amount) is not int or not 1<=amount<=9223372036854775807:raise ValueError()
    except (ValueError,TypeError,RecursionError,OverflowError):
        return error("Contestação inválida",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:return denied
        tx=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
        if tx is None:return error("Transação não encontrada",404)
        if amount>tx.amount_cents:return error("Valor contestado excede a transação",400)
        row,created=FinancialDispute.objects.get_or_create(commercial_transaction=tx,reference=ref,
            defaults={"actor":request.user,"claimant":claimant,"reason":reason,"amount_cents":amount})
        if (row.claimant,row.reason,row.amount_cents)!=(claimant,reason,amount):return error("Referência conflitante",409)
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="dispute.register",target=str(row.pk))
        return JsonResponse(serialize(row),status=201 if created else 200)
