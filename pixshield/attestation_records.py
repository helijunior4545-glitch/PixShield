import json
import uuid
from datetime import datetime,timezone as utc,timedelta
from django.db import transaction
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .source_registry import authorize
from .commercial import access,error
from .tenant import body
from .models import Organization,VerificationSource,AttestationKey,EvidenceAttestation,TransactionEvidence,AuditEvent
from .attestation import canonical_payload,decode_hex,signature_matches
from .evidence_integrity import integrity_status

def signed_payload(source,item,position,nonce,issued_at):
    data=json.loads(canonical_payload(source,item,position))
    data.update(schema="pixshield.attestation.v2",nonce=str(nonce),issued_at=issued_at.astimezone(utc.utc).isoformat(timespec="microseconds"))
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

@never_cache
@require_POST
def enroll_key(request,org_id,source_id):
    denied=authorize(request,org_id)
    if denied is not None:return denied
    try:
        data=body(request)
        if set(data)!={"public_key"}:raise ValueError()
        decode_hex(data["public_key"],64)
    except (ValueError,TypeError,RecursionError):return error("Chave inválida",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=authorize(request,org_id)
        if denied is not None:return denied
        source=VerificationSource.objects.filter(pk=source_id,organization_id=org_id).first()
        if source is None:return error("Fonte não encontrada",404)
        if source.revoked_at:return error("Fonte revogada",409)
        key,created=AttestationKey.objects.get_or_create(source=source,defaults={"public_key":data["public_key"]})
        if key.public_key!=data["public_key"]:return error("Chave já vinculada",409)
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="source.key.enroll",target=str(source.pk))
        return JsonResponse({"public_key":key.public_key,"identity_verified":False},status=201 if created else 200)

@never_cache
@require_POST
def submit_attestation(request,org_id,transaction_id,evidence_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    try:
        data=body(request)
        if set(data)!={"source_id","position","nonce","issued_at","signature"}:raise ValueError()
        source_id=uuid.UUID(data["source_id"])
        nonce=uuid.UUID(data["nonce"])
        issued=datetime.fromisoformat(data["issued_at"])
        if issued.utcoffset() is None or data["position"] not in ("confirm","contradict","unknown"):raise ValueError()
        decode_hex(data["signature"],128)
    except (ValueError,TypeError,AttributeError,OverflowError,RecursionError):return error("Atestação inválida",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:return denied
        item=TransactionEvidence.objects.filter(pk=evidence_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).first()
        source=VerificationSource.objects.filter(pk=source_id,organization_id=org_id).first()
        if item is None or source is None:return error("Registro não encontrado",404)
        key=AttestationKey.objects.filter(source=source).first()
        if source.revoked_at or key is None or item.kind not in source.evidence_kinds or integrity_status(item)!="match":return error("Atestação não autorizada",409)
        now=timezone.now()
        if issued<now-timedelta(minutes=5) or issued>now+timedelta(seconds=30):return error("Atestação fora da validade",409)
        if not signature_matches(key.public_key,data["signature"],signed_payload(source,item,data["position"],nonce,issued)):return error("Assinatura inválida",400)
        if EvidenceAttestation.objects.filter(key=key,nonce=nonce).exists():return error("Nonce reutilizado",409)
        row=EvidenceAttestation.objects.create(key=key,evidence=item,nonce=nonce,issued_at=issued,position=data["position"],signature=data["signature"],record_sha256=item.record_sha256)
        AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="attestation.record",target=str(row.pk))
        return JsonResponse({"id":row.pk,"signature_matches":True,"key_binding":"administratively_registered","identity_verified":False,"independently_verified":False,"conclusion":"inconclusive"},status=201)
