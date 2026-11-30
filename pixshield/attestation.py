import json
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .commercial import access,error
from .tenant import body
from .models import VerificationSource,TransactionEvidence
from .evidence_integrity import integrity_status

def canonical_payload(source,item,position):
    return json.dumps({"schema":"pixshield.attestation.v1","organization_id":str(source.organization_id),
        "source_id":str(source.pk),"transaction_id":str(item.commercial_transaction_id),
        "evidence_id":str(item.pk),"record_sha256":item.record_sha256,
        "content_sha256":item.content_sha256,"position":position},
        sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

def decode_hex(value,length):
    if not isinstance(value,str) or not re.fullmatch("[a-f0-9]{%d}"%length,value):
        raise ValueError("Invalid encoding")
    return bytes.fromhex(value)

def signature_matches(public_key,signature,payload):
    try:
        Ed25519PublicKey.from_public_bytes(decode_hex(public_key,64)).verify(decode_hex(signature,128),payload)
        return True
    except (InvalidSignature,ValueError):
        return False

@never_cache
@require_POST
def attestation_preview(request,org_id,transaction_id,evidence_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    item=TransactionEvidence.objects.filter(pk=evidence_id,commercial_transaction_id=transaction_id,
        commercial_transaction__organization_id=org_id).first()
    if item is None:return error("Evidência não encontrada",404)
    try:
        data=body(request)
        if set(data)!={"source_id","position","public_key","signature"}:raise ValueError()
        import uuid
        source_id=uuid.UUID(data["source_id"]) if isinstance(data["source_id"],str) else None
        if source_id is None or data["position"] not in ("confirm","contradict","unknown"):raise ValueError()
        decode_hex(data["public_key"],64)
        decode_hex(data["signature"],128)
    except (ValueError,TypeError,RecursionError):
        return error("Atestação inválida",400)
    source=VerificationSource.objects.filter(pk=source_id,organization_id=org_id).first()
    if source is None:return error("Fonte não encontrada",404)
    if source.revoked_at or item.kind not in source.evidence_kinds:return error("Fonte não autorizada",409)
    if integrity_status(item)!="match":return error("Integridade não confirmada",409)
    matches=signature_matches(data["public_key"],data["signature"],canonical_payload(source,item,data["position"]))
    return JsonResponse({"signature_matches":matches,"algorithm":"Ed25519","key_binding":"unregistered",
        "source_authenticated":False,"independently_verified":False,"persisted":False,
        "conclusion":"inconclusive","disclaimer":"Prévia criptográfica com chave fornecida pelo solicitante. Não comprova identidade, independência ou veracidade."})
