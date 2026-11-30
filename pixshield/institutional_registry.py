from django.db import transaction
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import error,identifier
from .tenant import body
from .source_registry import authorize
from .models import Organization,InstitutionalIntegration,AuditEvent

CAPABILITIES={
    "bank":{"payment","refund","dispute"},
    "payment_provider":{"payment","refund","dispute"},
    "erp":{"order","payment","delivery","refund"},
    "marketplace":{"order","payment","delivery","communication","refund","dispute"},
    "carrier":{"delivery"},
}

def serialize(row):
    return {"id":str(row.pk),"reference":row.reference,"institution_type":row.institution_type,
        "requested_scopes":row.scopes,"effective_scopes":[],"status":"revoked" if row.revoked_at else "registered",
        "identity_verified":False,"external_authorization_verified":False,"connected":False,
        "created_at":row.created_at,"revoked_at":row.revoked_at,"funds_action":"none"}

@never_cache
@require_http_methods(["GET","POST"])
def integrations(request,org_id):
    denied=authorize(request,org_id)
    if denied is not None:return denied
    if request.method=="GET":
        rows=list(InstitutionalIntegration.objects.filter(organization_id=org_id).order_by("created_at","id")[:501])
        return JsonResponse({"integrations":[serialize(r) for r in rows[:500]],"truncated":len(rows)>500})
    try:
        d=body(request)
        if not isinstance(d,dict) or set(d)!={"reference","institution_type","requested_scopes"}:raise ValueError()
        ref=identifier(d["reference"],120)
        typ=d["institution_type"]
        scopes=d["requested_scopes"]
        if not isinstance(typ,str) or typ not in CAPABILITIES or not isinstance(scopes,list) or not 1<=len(scopes)<=len(CAPABILITIES[typ]):raise ValueError()
        if any(not isinstance(s,str) or s not in CAPABILITIES[typ] for s in scopes) or len(set(scopes))!=len(scopes):raise ValueError()
        scopes=sorted(scopes)
    except (ValueError,TypeError,RecursionError):return error("Integração inválida",400)
    with transaction.atomic():
        if not Organization.objects.select_for_update().filter(pk=org_id).first():return error("Organização não encontrada",404)
        denied=authorize(request,org_id)
        if denied is not None:return denied
        row,created=InstitutionalIntegration.objects.get_or_create(organization_id=org_id,reference=ref,defaults={"actor":request.user,"institution_type":typ,"scopes":scopes})
        if row.revoked_at or row.institution_type!=typ or row.scopes!=scopes:return error("Referência conflitante ou revogada",409)
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="institution.register",target=str(row.pk))
        return JsonResponse(serialize(row),status=201 if created else 200)

@never_cache
@require_http_methods(["POST"])
def revoke_integration(request,org_id,integration_id):
    denied=authorize(request,org_id)
    if denied is not None:return denied
    with transaction.atomic():
        if not Organization.objects.select_for_update().filter(pk=org_id).first():return error("Organização não encontrada",404)
        denied=authorize(request,org_id)
        if denied is not None:return denied
        row=InstitutionalIntegration.objects.filter(organization_id=org_id,pk=integration_id).first()
        if row is None:return error("Integração não encontrada",404)
        if row.revoked_at is None:
            row.revoked_at=timezone.now()
            row.save(update_fields=["revoked_at"])
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="institution.revoke",target=str(row.pk))
        return JsonResponse(serialize(row))
