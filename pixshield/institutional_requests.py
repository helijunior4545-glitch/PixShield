import uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods,require_POST
from .commercial import access,error
from .tenant import body
from .models import Organization,InstitutionalIntegration,InstitutionalVerificationRequest,InstitutionalReceipt,InstitutionalKey,FinancialDispute,TransactionEvidence,AuditEvent
from .dossier_snapshots import canonical,digest

def serialize(row):
    return {"id":str(row.pk),"dispute_id":str(row.dispute_id),"evidence_id":str(row.evidence_id),"integration_id":str(row.integration_id),"receipt_id":str(row.receipt_id) if row.receipt_id else None,"status":"candidate_linked" if row.receipt_id else "draft","dispatched":False,"response_authenticated_as_request_reply":False,"independently_verified":False,"funds_action":"none"}

@never_cache
@require_http_methods(["GET","POST"])
def requests(request,org_id,integration_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    scope=InstitutionalIntegration.objects.filter(pk=integration_id,organization_id=org_id)
    if not scope.exists():return error("Integração não encontrada",404)
    if request.method=="GET":
        rows=list(InstitutionalVerificationRequest.objects.filter(integration_id=integration_id).order_by("-created_at","id")[:101])
        return JsonResponse({"requests":[serialize(r) for r in rows[:100]],"truncated":len(rows)>100})
    try:
        d=body(request)
        if not isinstance(d,dict) or set(d)!={"dispute_id","evidence_id"}:raise ValueError()
        did,eid=(uuid.UUID(d[k]) for k in ("dispute_id","evidence_id"))
    except (ValueError,TypeError,AttributeError,RecursionError):return error("Solicitação inválida",400)
    with transaction.atomic():
        if not Organization.objects.select_for_update().filter(pk=org_id).first():return error("Organização não encontrada",404)
        denied=access(request,org_id)
        if denied is not None:return denied
        i=scope.first()
        if i is None:return error("Integração não encontrada",404)
        if i.revoked_at:return error("Integração revogada",409)
        dispute=FinancialDispute.objects.filter(pk=did,commercial_transaction__organization_id=org_id).first()
        if dispute is None:return error("Contestação não encontrada",404)
        e=TransactionEvidence.objects.filter(pk=eid,commercial_transaction_id=dispute.commercial_transaction_id).first()
        if e is None:return error("Evidência não encontrada",404)
        if e.kind not in i.scopes:return error("Escopo inválido",403)
        row,created=InstitutionalVerificationRequest.objects.get_or_create(integration=i,dispute=dispute,evidence=e,defaults={"actor":request.user})
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="institution.request.draft",target=str(row.pk))
        return JsonResponse(serialize(row),status=201 if created else 200)

@never_cache
@require_POST
def link_candidate(request,org_id,integration_id,request_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    try:
        d=body(request)
        if not isinstance(d,dict) or set(d)!={"receipt_id"} or not isinstance(d["receipt_id"],str) or not d["receipt_id"].isascii() or not d["receipt_id"].isdigit() or len(d["receipt_id"])>19:raise ValueError()
        rid=int(d["receipt_id"])
        if not 1<=rid<=9223372036854775807:raise ValueError()
    except (ValueError,TypeError,RecursionError):return error("Registro inválido",400)
    with transaction.atomic():
        if not Organization.objects.select_for_update().filter(pk=org_id).first():return error("Organização não encontrada",404)
        denied=access(request,org_id)
        if denied is not None:return denied
        row=InstitutionalVerificationRequest.objects.select_related("integration","dispute","evidence").filter(pk=request_id,integration_id=integration_id,integration__organization_id=org_id).first()
        if row is None:return error("Solicitação não encontrada",404)
        if row.integration.revoked_at:return error("Integração revogada",409)
        receipt=InstitutionalReceipt.objects.filter(pk=rid,integration_id=integration_id).first()
        if receipt is None:return error("Registro não encontrado",404)
        key=InstitutionalKey.objects.filter(integration_id=integration_id).first()
        try:
            p=receipt.envelope
            record=p["record"]
            if key is None or digest(p)!=receipt.sha256 or p["schema"]!="pixshield.institutional.exchange.v1" or p["organization_id"]!=str(org_id) or p["integration_id"]!=str(integration_id) or p["transaction_id"]!=str(row.dispute.commercial_transaction_id) or record["event_id"]!=receipt.event_id or record["kind"]!=row.evidence.kind or record["kind"] not in row.integration.scopes or record["source_reference"]!=row.evidence.source_reference or record["content_sha256"]!=row.evidence.content_sha256:raise ValueError()
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(key.public_key)).verify(bytes.fromhex(receipt.signature),canonical(p).encode("ascii"))
        except (ValueError,TypeError,KeyError,InvalidSignature,RecursionError):return error("Registro incompatível ou adulterado",409)
        if row.receipt_id and row.receipt_id!=rid:return error("Vínculo conflitante",409)
        if row.receipt_id is None:
            row.receipt=receipt
            row.save(update_fields=["receipt"])
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="institution.request.candidate",target=str(row.pk))
        return JsonResponse(serialize(row))
