from django.db import transaction
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import error,identifier
from .tenant import body
from .models import Membership,Organization,VerificationSource,AuditEvent
from .verification_sources import METHODS

def authorize(request,org_id):
    if not request.user.is_authenticated:
        return error("Autenticação obrigatória",401)
    member=Membership.objects.filter(user=request.user,organization_id=org_id).first()
    if member is None:
        return error("Organização não encontrada",404)
    if request.method!="GET" and member.role!="owner":
        return error("Sem permissão",403)

def serialize(item):
    return {"id":str(item.pk),"reference":item.reference,"source_type":item.source_type,
        "evidence_kinds":item.evidence_kinds,"status":"revoked" if item.revoked_at else "registered",
        "identity_verified":False,"independence_verified":False,"eligible_for_attestation":False,
        "created_at":item.created_at,"revoked_at":item.revoked_at}

@never_cache
@require_http_methods(["GET","POST"])
def sources(request,org_id):
    denied=authorize(request,org_id)
    if denied is not None:return denied
    if request.method=="GET":
        rows=list(VerificationSource.objects.filter(organization_id=org_id).order_by("created_at","id")[:501])
        return JsonResponse({"sources":[serialize(i) for i in rows[:500]],"truncated":len(rows)>500})
    try:
        data=body(request)
        if set(data)!={"reference","source_type","evidence_kinds"}:raise ValueError()
        ref=identifier(data["reference"],120)
        typ=data["source_type"]
        kinds=data["evidence_kinds"]
        if not isinstance(typ,str) or not isinstance(kinds,list) or not 1<=len(kinds)<=len(METHODS):raise ValueError()
        if any(not isinstance(k,str) or k not in METHODS or typ not in METHODS[k] for k in kinds):raise ValueError()
        if len(set(kinds))!=len(kinds):raise ValueError()
        kinds=sorted(kinds)
    except (ValueError,TypeError,RecursionError):
        return error("Fonte inválida",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=authorize(request,org_id)
        if denied is not None:return denied
        item,created=VerificationSource.objects.get_or_create(organization_id=org_id,reference=ref,
            defaults={"actor":request.user,"source_type":typ,"evidence_kinds":kinds})
        if item.revoked_at or item.source_type!=typ or item.evidence_kinds!=kinds:
            return error("Referência conflitante ou revogada",409)
        if created:AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="source.register",target=str(item.pk))
        return JsonResponse(serialize(item),status=201 if created else 200)

@never_cache
@require_http_methods(["POST"])
def revoke_source(request,org_id,source_id):
    denied=authorize(request,org_id)
    if denied is not None:return denied
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=authorize(request,org_id)
        if denied is not None:return denied
        item=VerificationSource.objects.filter(organization_id=org_id,pk=source_id).first()
        if item is None:return error("Fonte não encontrada",404)
        if item.revoked_at is None:
            item.revoked_at=timezone.now()
            item.save(update_fields=["revoked_at"])
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="source.revoke",target=str(item.pk))
        return JsonResponse(serialize(item))
