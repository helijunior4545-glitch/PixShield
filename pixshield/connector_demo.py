"""Isolated synthetic connector demonstration; never enrolls institutional keys."""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.cache import never_cache
from .dossier_snapshots import canonical, digest
from .institutional_registry import CAPABILITIES

def simulate(kind):
    request = {"schema":"pixshield.demo.request.v1","connector":kind,"reference":"SYNTHETIC-001","scope":"payment"}
    response = {"schema":"pixshield.demo.response.v1","request_sha256":digest(request),"amount_cents":"12500","currency":"BRL","synthetic":True}
    key = Ed25519PrivateKey.generate()
    public = key.public_key()
    signature = key.sign(canonical(response).encode("ascii"))
    public.verify(signature,canonical(response).encode("ascii"))
    altered = dict(response,amount_cents="12501")
    try:
        public.verify(signature,canonical(altered).encode("ascii"))
        rejected = False
    except InvalidSignature:
        rejected = True
    return {"request":request,"response":response,"response_sha256":digest(response),"public_key":public.public_bytes_raw().hex(),"signature":signature.hex(),"signature_verified":True,"request_correlated":response["request_sha256"]==digest(request),"tampering_rejected":rejected,"synthetic":True,"persisted":False,"external_authorization_verified":False,"independently_verified":False,"funds_action":"none"}

@never_cache
@require_GET
def demo(request):
    return render(request,"pixshield/connector_demo.html")

@never_cache
@require_POST
def demo_api(request):
    from .tenant import body
    try:
        data=body(request)
        if not isinstance(data,dict) or set(data)!={"connector"} or not isinstance(data["connector"],str) or data["connector"] not in CAPABILITIES or "payment" not in CAPABILITIES[data["connector"]]:
            raise ValueError()
    except (ValueError,TypeError,RecursionError):
        return JsonResponse({"error":"Conector inválido"},status=400)
    return JsonResponse(simulate(data["connector"]))
