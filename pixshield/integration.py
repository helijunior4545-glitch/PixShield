import hashlib,secrets
from datetime import timedelta
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import IntegrationKey,Membership,Organization,AuditEvent,OrganizationQuota
from .tenant import body
from .intelligence import investigate
from .threat import enrich
from .security_events import record

def digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()

@never_cache
@require_http_methods(["GET","POST","DELETE"])
def credentials(request,org_id,key_id=None):
    if not request.user.is_authenticated:return JsonResponse({"error":"Authentication required"},status=401)
    m=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not m:return JsonResponse({"error":"Not found"},status=404)
    if m.role!="owner":return JsonResponse({"error":"Forbidden"},status=403)
    qs=IntegrationKey.objects.filter(organization_id=org_id)
    if request.method=="GET":
        return JsonResponse({"keys":list(qs.order_by("-created_at").values("id","label","scope","active","created_at","total_requests","expires_at")[:100])})
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        if request.method=="DELETE" and key_id:
            key=qs.select_for_update().filter(pk=key_id).first()
            if not key:return JsonResponse({"error":"Not found"},status=404)
            record(key,"credential.revoked","info")
            key.active=False;key.save(update_fields=["active"])
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="integration.revoke",target=str(key.pk))
            return JsonResponse({"revoked":True})
        if request.method=="POST" and key_id:
            key=qs.select_for_update().filter(pk=key_id).first()
            if not key:return JsonResponse({"error":"Not found"},status=404)
            if not key.active:return JsonResponse({"error":"Credential revoked"},status=409)
            try:
                data=body(request)
                days=data.get("expires_in_days",90)
                if set(data)-{"expires_in_days"} or type(days) is not int or not 1<=days<=365:
                    raise ValueError("Invalid rotation input")
            except ValueError as e:return JsonResponse({"error":str(e)},status=400)
            token="ps_"+secrets.token_urlsafe(32)
            record(key,"credential.rotated","info")
            key.digest=digest(token)
            key.expires_at=timezone.now()+timedelta(days=days)
            key.save(update_fields=["digest","expires_at"])
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="integration.rotate",target=str(key.pk))
            return JsonResponse({"id":str(key.pk),"token":token,"scope":key.scope,"expires_at":key.expires_at.isoformat()})
        if request.method!="POST" or key_id:return JsonResponse({"error":"Invalid operation"},status=405)
        try:
            data=body(request);label=data.get("label");scope=data.get("scope","analyze")
            days=data.get("expires_in_days",90)
            if type(days) is not int or not 1<=days<=365:
                raise ValueError("Invalid expiration period")
            if not isinstance(label,str) or not label.strip() or len(label)>120 or scope not in ("analyze","analyze_basic","evidence_ingest"):raise ValueError("Invalid label or scope")
        except ValueError as e:return JsonResponse({"error":str(e)},status=400)
        if qs.filter(active=True).count()>=20:return JsonResponse({"error":"Active key limit"},status=409)
        token="ps_"+secrets.token_urlsafe(32)
        key=qs.create(organization_id=org_id,label=label.strip(),digest=digest(token),scope=scope,expires_at=timezone.now()+timedelta(days=days))
        record(key,"credential.issued","info")
        AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="integration.create",target=str(key.pk))
        return JsonResponse({"id":str(key.pk),"token":token,"scope":scope,"expires_at":key.expires_at.isoformat()},status=201)

@csrf_exempt
@never_cache
@require_http_methods(["POST"])
def external_analyze(request):
    auth=request.headers.get("Authorization","")
    if not auth.startswith("Bearer ps_") or len(auth)!=53 or not auth.isascii():return JsonResponse({"error":"Invalid credential"},status=401)
    with transaction.atomic():
        candidate=IntegrationKey.objects.filter(digest=digest(auth[7:])).values("organization_id").first()
        if not candidate:return JsonResponse({"error":"Invalid credential"},status=401)
        Organization.objects.select_for_update().get(pk=candidate["organization_id"])
        key=IntegrationKey.objects.select_for_update().filter(digest=digest(auth[7:])).first()
        if not key:return JsonResponse({"error":"Invalid credential"},status=401)
        if not key.active:
            record(key,"credential.revoked_attempt","high")
            return JsonResponse({"error":"Invalid credential"},status=401)
        now=timezone.now()
        if key.expires_at is not None and key.expires_at<=now:
            record(key,"credential.expired","medium")
            return JsonResponse({"error":"Invalid credential"},status=401)
        if key.scope not in ("analyze","analyze_basic"):
            return JsonResponse({"error":"Forbidden scope"},status=403)
        if not key.window_start or now-key.window_start>=timedelta(minutes=1):
            key.window_start=now;key.window_count=0
        if key.window_count>=60:
            record(key,"quota.credential","medium")
            response=JsonResponse({"error":"Rate limit"},status=429);response["Retry-After"]="60";return response
        quota,_=OrganizationQuota.objects.get_or_create(organization_id=key.organization_id)
        if not quota.window_start or now-quota.window_start>=timedelta(minutes=1):
            quota.window_start=now;quota.window_count=0
        if quota.window_count>=300:
            record(key,"quota.organization","high")
            response=JsonResponse({"error":"Organization rate limit"},status=429);response["Retry-After"]="60";return response
        quota.window_count+=1
        quota.save(update_fields=["window_start","window_count"])
        key.window_count+=1;key.total_requests+=1;key.save(update_fields=["window_start","window_count","total_requests"])
    try:
        data=body(request)
        if set(data)-{"payload","message","url"}:raise ValueError("Unknown input")
        evidence=investigate(data.get("payload",""),data.get("message",""),data.get("url",""))
        if key.scope=="analyze":evidence=enrich(key.organization_id,data.get("url",""),evidence)
        return JsonResponse(evidence)
    except (ValueError,TypeError,UnicodeError) as e:return JsonResponse({"error":str(e)},status=400)
