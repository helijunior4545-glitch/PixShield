from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import JsonResponse
from .models import Membership,AuditEvent
from .policy import config
@require_GET
@never_cache
@ensure_csrf_cookie
def automation(request):
    memberships=Membership.objects.filter(user=request.user,role="owner").select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/automation.html",{"memberships":memberships})
@require_GET
@never_cache
def operational_policy(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id).exists():
        return JsonResponse({"error":"Not found"},status=404)
    return JsonResponse({"sla_hours":config(org_id)["sla_hours"]})
@require_GET
@never_cache
def decisions(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id,role="owner").exists():
        return JsonResponse({"error":"Not found"},status=404)
    return JsonResponse({"events":list(AuditEvent.objects.filter(organization_id=org_id,action__in=["policy.update","alert.auto_create","alert.auto_escalate"]).order_by("-created_at","-pk").values("action","target","created_at")[:100])})
