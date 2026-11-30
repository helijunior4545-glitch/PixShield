import hashlib
import hmac
import json
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction,connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error
from .tenant import body
from .models import DossierSnapshot,FinancialDispute,Organization,AuditEvent
from .dossier import build_dossier

def exact(value,key=""):
    if isinstance(value,dict):
        return {k:exact(v,k if not key.endswith("_cents") else key) for k,v in value.items()}
    if isinstance(value,list):return [exact(v,key) for v in value]
    if type(value) is int and key.endswith("_cents"):return str(value)
    return value

def canonical(value):
    return json.dumps(value,cls=DjangoJSONEncoder,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)

def digest(payload):
    return hashlib.sha256(canonical(payload).encode("ascii")).hexdigest()

def serialize(row,include=False):
    valid=hmac.compare_digest(row.sha256,digest(row.payload))
    data={"id":str(row.pk),"version":row.version,"sha256":row.sha256,"created_at":row.created_at,
        "integrity":"match" if valid else "mismatch","external_anchor_verified":False}
    if include and valid:data["payload"]=row.payload
    return data

@never_cache
@require_http_methods(["GET","POST"])
def snapshots(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    scope=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).select_related("commercial_transaction")
    if request.method=="GET":
        if not scope.exists():return error("Contestação não encontrada",404)
        rows=list(DossierSnapshot.objects.filter(dispute_id=dispute_id).order_by("-version")[:101])
        return JsonResponse({"snapshots":[serialize(r) for r in rows[:100]],"truncated":len(rows)>100})
    try:
        if body(request)!={"action":"capture"}:raise ValueError()
    except (ValueError,TypeError,RecursionError):return error("Ação inválida",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:return denied
        dispute=scope.first()
        if dispute is None:return error("Contestação não encontrada",404)
        payload=exact(build_dossier(dispute))
        payload.update(persisted=True,status="captured_draft")
        payload["coverage"]["snapshot_consistency"]="organization_write_lock" if connection.vendor=="postgresql" else "not_atomic"
        payload["coverage"]["atomic_database_snapshot"]=False
        payload=json.loads(canonical(payload))
        previous=DossierSnapshot.objects.filter(dispute=dispute).order_by("-version").first()
        row=DossierSnapshot.objects.create(dispute=dispute,actor=request.user,version=previous.version+1 if previous else 1,payload=payload,sha256=digest(payload))
        AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="dossier.capture",target=str(row.pk))
        return JsonResponse(serialize(row,True),status=201)

@never_cache
@require_http_methods(["GET"])
def snapshot_detail(request,org_id,transaction_id,dispute_id,snapshot_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    row=DossierSnapshot.objects.filter(pk=snapshot_id,dispute_id=dispute_id,dispute__commercial_transaction_id=transaction_id,dispute__commercial_transaction__organization_id=org_id).first()
    if row is None:return error("Dossiê não encontrado",404)
    data=serialize(row,True)
    return JsonResponse(data,status=200 if data["integrity"]=="match" else 409)
