import re
from datetime import datetime,timezone
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .commercial import error,access
from .source_registry import authorize
from .tenant import body
from .institutional_protocol import normalize
from .dossier_snapshots import canonical,digest
from .models import Organization,InstitutionalIntegration,InstitutionalKey,InstitutionalReceipt,CommercialTransaction,AuditEvent

def hex_value(v,n):
    if not isinstance(v,str) or not re.fullmatch("[a-f0-9]{%d}"%n,v):raise ValueError()
    return v

@never_cache
@require_POST
def register_key(request,org_id,integration_id):
    denied=authorize(request,org_id)
    if denied is not None:return denied
    try:
        d=body(request)
        if not isinstance(d,dict) or set(d)!={"public_key"}:raise ValueError()
        key=hex_value(d["public_key"],64)
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key))
    except (ValueError,TypeError,RecursionError):return error("Chave inválida",400)
    with transaction.atomic():
        if not Organization.objects.select_for_update().filter(pk=org_id).first():return error("Organização não encontrada",404)
        denied=authorize(request,org_id)
        if denied is not None:return denied
        row=InstitutionalIntegration.objects.filter(pk=integration_id,organization_id=org_id).first()
        if row is None:return error("Integração não encontrada",404)
        if row.revoked_at:return error("Integração revogada",409)
        k,created=InstitutionalKey.objects.get_or_create(integration=row,defaults={"public_key":key})
        if k.public_key!=key:return error("Chave conflitante",409)
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="institution.key.register",target=str(row.pk))
        return JsonResponse({"public_key":key,"identity_verified":False,"external_authorization_verified":False},status=201 if created else 200)

@never_cache
@require_POST
def receive(request,org_id,integration_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    try:
        d=body(request)
        if not isinstance(d,dict) or set(d)!={"record","issued_at","signature"}:raise ValueError()
        record=normalize(d["record"])
        sig=hex_value(d["signature"],128)
        stamp=d["issued_at"]
        if not isinstance(stamp,str) or len(stamp)>40:raise ValueError()
        dt=datetime.fromisoformat(stamp)
        if dt.tzinfo is None:raise ValueError()
        dt=dt.astimezone(timezone.utc)
        stamp=dt.isoformat(timespec="microseconds")
    except (ValueError,TypeError,OverflowError,RecursionError):return error("Envelope inválido",400)
    with transaction.atomic():
        if not Organization.objects.select_for_update().filter(pk=org_id).first():return error("Organização não encontrada",404)
        denied=access(request,org_id)
        if denied is not None:return denied
        row=InstitutionalIntegration.objects.filter(pk=integration_id,organization_id=org_id).first()
        if row is None:return error("Integração não encontrada",404)
        if row.revoked_at:return error("Integração revogada",409)
        if record["kind"] not in row.scopes:return error("Escopo inválido",403)
        key=InstitutionalKey.objects.filter(integration=row).first()
        if key is None:return error("Chave não cadastrada",403)
        tx=CommercialTransaction.objects.filter(organization_id=org_id,reference=record["transaction_reference"]).first()
        if tx is None:return error("Transação não encontrada",404)
        envelope={"schema":"pixshield.institutional.exchange.v1","organization_id":str(org_id),"integration_id":str(row.pk),"transaction_id":str(tx.pk),"issued_at":stamp,"record":record}
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(key.public_key)).verify(bytes.fromhex(sig),canonical(envelope).encode("ascii"))
        except (InvalidSignature,ValueError):return error("Assinatura inválida",403)
        if abs((datetime.now(timezone.utc)-dt).total_seconds())>300:return error("Assinatura expirada",409)
        sha=digest(envelope)
        receipt,created=InstitutionalReceipt.objects.get_or_create(integration=row,event_id=record["event_id"],defaults={"envelope":envelope,"sha256":sha,"signature":sig})
        if not created and (receipt.sha256!=sha or receipt.signature!=sig or digest(receipt.envelope)!=sha):return error("Evento conflitante",409)
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="institution.receipt",target=str(receipt.pk))
        return JsonResponse({"id":str(receipt.pk),"sha256":sha,"status":"quarantined","signature_verified":True,"identity_verified":False,"external_authorization_verified":False,"independently_verified":False,"funds_action":"none"},status=201 if created else 200)
