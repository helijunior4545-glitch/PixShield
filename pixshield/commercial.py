import re
from datetime import datetime, timezone as utc_timezone
from django.utils import timezone
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from .models import Membership, Organization, CommercialTransaction, TransactionEvidence, AuditEvent
from .tenant import body
from .evidence_integrity import record_digest, integrity_status

KINDS=("order","payment","delivery","communication","refund","dispute","other")

def error(message,status):
    return JsonResponse({"error":message},status=status)

def access(request,org_id):
    if not request.user.is_authenticated:
        return error("Autenticação obrigatória",401)
    member=Membership.objects.filter(user=request.user,organization_id=org_id).first()
    if member is None:
        return error("Organização não encontrada",404)
    if request.method=="POST" and member.role not in ("owner","analyst"):
        return error("Sem permissão",403)

def identifier(value,limit):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,%d}" % limit,value):
        raise ValueError("Referência inválida")
    return value

@never_cache
@require_http_methods(["GET","POST"])
def commercial_transactions(request,org_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    if request.method=="GET":
        rows=CommercialTransaction.objects.filter(organization_id=org_id).order_by("-created_at","id")[:100]
        return JsonResponse({"transactions":list(rows.values("id","reference","amount_cents","created_at"))})
    try:
        data=body(request)
        if set(data)!={"reference","amount_cents"}:
            raise ValueError("Campos inválidos")
        ref=identifier(data["reference"],120)
        amount=data["amount_cents"]
        if type(amount) is not int or not 1<=amount<=9223372036854775807:
            raise ValueError("Valor inválido")
    except (ValueError,RecursionError,OverflowError):
        return error("Dados inválidos",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:
            return denied
        row,created=CommercialTransaction.objects.get_or_create(organization_id=org_id,reference=ref,defaults={"amount_cents":amount})
        if not created and row.amount_cents!=amount:
            return error("Referência já utilizada com outro valor",409)
        if created:
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="commercial.create",target=str(row.pk))
    return JsonResponse({"id":row.pk,"reference":row.reference,"amount_cents":row.amount_cents},status=201 if created else 200)

@never_cache
@require_http_methods(["GET","POST"])
def evidence(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(organization_id=org_id,pk=transaction_id).first()
    if row is None:
        return error("Transação não encontrada",404)
    if request.method=="GET":
        rows=TransactionEvidence.objects.filter(commercial_transaction=row).order_by("created_at","id")[:100]
        return JsonResponse({"evidence":list(rows.values("id","kind","source_reference","content_sha256","created_at","occurred_at")),"verification":"unverified"})
    try:
        data=body(request)
        if not {"kind","source_reference","content_sha256"}<=set(data) or set(data)-{"kind","source_reference","content_sha256","occurred_at"}:
            raise ValueError("Campos inválidos")
        kind=data["kind"]
        occurred=None
        if data.get("occurred_at") is not None:
            value=data["occurred_at"]
            if not isinstance(value,str) or len(value)>40 or "T" not in value:
                raise ValueError("Data inválida")
            occurred=datetime.fromisoformat(value.replace("Z","+00:00"))
            if timezone.is_naive(occurred):
                raise ValueError("Fuso obrigatório")
            occurred=occurred.astimezone(utc_timezone.utc)
            if occurred.year<2000 or occurred>timezone.now():
                raise ValueError("Data fora do intervalo")
        ref=identifier(data["source_reference"],160)
        digest=data["content_sha256"]
        if kind not in KINDS or not isinstance(digest,str) or not re.fullmatch("[a-f0-9]{64}",digest):
            raise ValueError("Evidência inválida")
    except (ValueError,RecursionError,OverflowError):
        return error("Dados inválidos",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:
            return denied
        item=TransactionEvidence.objects.create(commercial_transaction=row,actor=request.user,kind=kind,source_reference=ref,content_sha256=digest,occurred_at=occurred)
        item.record_sha256=record_digest(item)
        item.save(update_fields=["record_sha256"])
        AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="evidence.register",target=str(item.pk))
    return JsonResponse({"id":item.pk,"verification":"unverified","record_sha256":item.record_sha256},status=201)


@never_cache
@require_http_methods(["GET"])
def timeline(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(organization_id=org_id,pk=transaction_id).first()
    if row is None:
        return error("Transação não encontrada",404)
    qs=TransactionEvidence.objects.filter(commercial_transaction=row)
    dated=list(qs.filter(occurred_at__isnull=False).order_by("occurred_at","created_at","id")[:501])
    undated=list(qs.filter(occurred_at__isnull=True).order_by("created_at","id")[:501])
    def serialize(item):
        return {"id":item.pk,"kind":item.kind,"source_reference":item.source_reference,
                "occurred_at":item.occurred_at,"recorded_at":item.created_at,
                "verification":"unverified"}
    kinds={item.kind for item in dated[:500]+undated[:500]}
    truncated=len(dated)>500 or len(undated)>500
    return JsonResponse({"transaction_id":row.pk,"dated":[serialize(i) for i in dated[:500]],
        "undated":[serialize(i) for i in undated[:500]],"truncated":truncated,
        "missing_categories":None if truncated else [k for k in ("order","payment","delivery") if k not in kinds],
        "conclusion":"inconclusive","disclaimer":"Datas declaradas não são fatos verificados; categorias ausentes não demonstram fraude."})


@never_cache
@require_http_methods(["GET"])
def integrity(request,org_id,transaction_id,evidence_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    item=TransactionEvidence.objects.select_related("commercial_transaction").filter(
        pk=evidence_id,commercial_transaction_id=transaction_id,
        commercial_transaction__organization_id=org_id).first()
    if item is None:
        return error("Evidência não encontrada",404)
    return JsonResponse({"id":item.pk,"integrity":integrity_status(item),
        "record_sha256":item.record_sha256 or None,"verification":"unverified",
        "disclaimer":"Hash local não comprova autoria, conteúdo original ou resistência a alteração conjunta do registro e hash."})
