import re
from datetime import datetime,timezone
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .commercial import access,error,identifier
from .tenant import body
from .models import InstitutionalIntegration,CommercialTransaction
from .institutional_registry import CAPABILITIES
from .dossier_snapshots import digest

def normalize(data):
    fields={"schema","event_id","transaction_reference","kind","source_reference","content_sha256","occurred_at","amount_cents","currency"}
    if not isinstance(data,dict) or set(data)!=fields or data["schema"]!="pixshield.institutional.evidence.v1":raise ValueError()
    out=dict(data)
    for key in ("event_id","transaction_reference","source_reference"):
        out[key]=identifier(data[key],120)
    if not isinstance(data["kind"],str) or data["kind"] not in set().union(*CAPABILITIES.values()):raise ValueError()
    if not isinstance(data["content_sha256"],str) or not re.fullmatch("[a-f0-9]{64}",data["content_sha256"]):raise ValueError()
    if data["currency"]!="BRL":raise ValueError()
    amount=data["amount_cents"]
    if amount is not None and (not isinstance(amount,str) or not re.fullmatch("[1-9][0-9]{0,18}",amount) or int(amount)>9223372036854775807):raise ValueError()
    if data["kind"] in ("payment","refund") and amount is None:raise ValueError()
    stamp=data["occurred_at"]
    if not isinstance(stamp,str) or len(stamp)>40:raise ValueError()
    dt=datetime.fromisoformat(stamp)
    if dt.tzinfo is None:raise ValueError()
    dt=dt.astimezone(timezone.utc)
    if dt.year<2000 or dt>datetime.now(timezone.utc):raise ValueError()
    out["occurred_at"]=dt.isoformat(timespec="microseconds")
    return out

@never_cache
@require_POST
def preview(request,org_id,integration_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    row=InstitutionalIntegration.objects.filter(pk=integration_id,organization_id=org_id).first()
    if row is None:return error("Integração não encontrada",404)
    if row.revoked_at:return error("Integração revogada",409)
    try:
        data=normalize(body(request))
    except (ValueError,TypeError,OverflowError,RecursionError):return error("Registro inválido",400)
    if data["kind"] not in row.scopes:return error("Fora do escopo solicitado",403)
    tx=CommercialTransaction.objects.filter(organization_id=org_id,reference=data["transaction_reference"]).first()
    if tx is None:return error("Transação não encontrada",404)
    envelope={"organization_id":str(org_id),"integration_id":str(row.pk),"transaction_id":str(tx.pk),"record":data}
    return JsonResponse({"envelope":envelope,"sha256":digest(envelope),"status":"preview_only","persisted":False,"source_authenticated":False,"external_authorization_verified":False,"deduplication_enforced":False,"funds_action":"none"})
