from datetime import timedelta
from django.shortcuts import render
from django.views.decorators.http import require_GET,require_POST
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import JsonResponse
from django.db import transaction
from django.utils import timezone
from .models import Membership,Organization,ThreatIndicator,AuditEvent
from .threat import domain
from .tenant import body

@require_GET
@never_cache
@ensure_csrf_cookie
def watchlist(request):
    memberships=Membership.objects.filter(user=request.user).select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/watchlist.html",{"memberships":memberships})

@require_POST
@never_cache
def bulk(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    m=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not m:
        return JsonResponse({"error":"Not found"},status=404)
    if m.role not in ("owner","analyst"):
        return JsonResponse({"error":"Forbidden"},status=403)
    try:
        data=body(request)
        rows=data.get("domains")
        source=data.get("source")
        confidence=data.get("confidence",50)
        days=data.get("days",30)
        if not isinstance(rows,list) or not 1<=len(rows)<=100 or not isinstance(source,str) or not source.strip() or len(source)>160 or type(confidence) is not int or not 0<=confidence<=100 or type(days) is not int or not 1<=days<=365:
            raise ValueError("Invalid batch")
        hosts=sorted(set(domain(v) for v in rows))
        created=0
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=org_id)
            for host in hosts:
                item,new=ThreatIndicator.objects.get_or_create(organization_id=org_id,domain=host,defaults={"source":source.strip(),"confidence":confidence,"expires_at":timezone.now()+timedelta(days=days)})
                if new:
                    created+=1
                    AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="indicator.import",target=str(item.pk))
        return JsonResponse({"created":created,"skipped":len(hosts)-created,"duplicates":len(rows)-len(hosts)})
    except ValueError as e:
        return JsonResponse({"error":str(e)},status=400)
