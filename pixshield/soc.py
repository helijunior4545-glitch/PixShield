from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import JsonResponse
from .models import Membership
@require_GET
@never_cache
@ensure_csrf_cookie
def soc(request):
    memberships=Membership.objects.filter(user=request.user).select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/soc.html",{"memberships":memberships})
@require_GET
@never_cache
def assignees(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id,role__in=["owner","analyst"]).exists():
        return JsonResponse({"error":"Not found"},status=404)
    return JsonResponse({"assignees":list(Membership.objects.filter(organization_id=org_id,role__in=["owner","analyst"],user__is_active=True).values("user_id","user__username").order_by("user__username"))})
