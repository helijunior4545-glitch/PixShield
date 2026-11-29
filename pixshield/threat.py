import re
from datetime import timedelta
from urllib.parse import urlsplit
from django.utils import timezone
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import ThreatIndicator,Membership,AuditEvent,Organization
from .intelligence import digest

def domain(value):
    if not isinstance(value,str):
        raise ValueError("Invalid domain")
    try:
        value=value.strip().rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise ValueError("Invalid domain")
    if len(value)>253 or "." not in value or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",p) for p in value.split(".")):
        raise ValueError("Invalid domain")
    return value

def enrich(org_id,url,evidence):
    if not url:
        return evidence
    try:
        host=domain(urlsplit(url).hostname)
    except ValueError:
        return evidence
    item=ThreatIndicator.objects.filter(organization_id=org_id,domain=host,active=True,expires_at__gt=timezone.now()).first()
    if item:
        report=evidence["report"]
        report["watchlist_matches"]=[{"indicator_id":str(item.pk),"confidence":item.confidence,"source":item.source}]
        report["findings"].append({"code":"WATCHLIST_DOMAIN","source":"watchlist","severity":"warning","message":"Correspondência exata em lista interna; requer revisão humana","points":0})
        evidence["sha256"]=digest(report)
    return evidence

@require_http_methods(["GET","POST","PATCH"])
def indicators(request,org_id,indicator_id=None):
    from .tenant import body
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    m=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not m:
        return JsonResponse({"error":"Not found"},status=404)
    qs=ThreatIndicator.objects.filter(organization_id=org_id)
    if request.method=="GET":
        response=JsonResponse({"indicators":list(qs.order_by("domain").values("id","domain","source","confidence","active","expires_at")[:500])})
        response["Cache-Control"]="no-store"
        return response
    if m.role not in ("owner","analyst"):
        return JsonResponse({"error":"Forbidden"},status=403)
    try:
        data=body(request)
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=org_id)
            if request.method=="POST" and indicator_id is None:
                host=domain(data.get("domain"))
                source=data.get("source")
                confidence=data.get("confidence",50)
                days=data.get("days",30)
                if not isinstance(source,str) or not source.strip() or len(source)>160 or type(confidence) is not int or not 0<=confidence<=100 or type(days) is not int or not 1<=days<=365:
                    raise ValueError("Invalid indicator")
                item,created=qs.update_or_create(domain=host,defaults={"organization_id":org_id,"source":source.strip(),"confidence":confidence,"active":True,"expires_at":timezone.now()+timedelta(days=days)})
            elif request.method=="PATCH" and indicator_id:
                item=qs.filter(pk=indicator_id).first()
                if not item:
                    return JsonResponse({"error":"Not found"},status=404)
                if type(data.get("active")) is not bool:
                    raise ValueError("Invalid active flag")
                item.active=data["active"]
                item.save(update_fields=["active"])
                created=False
            else:
                return JsonResponse({"error":"Invalid operation"},status=405)
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="indicator.update",target=str(item.pk))
        return JsonResponse({"id":str(item.pk),"active":item.active},status=201 if created else 200)
    except ValueError as e:
        return JsonResponse({"error":str(e)},status=400)
