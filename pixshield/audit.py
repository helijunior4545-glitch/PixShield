from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .models import AuditEvent, Membership
@require_GET
def audit(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    member=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not member:
        return JsonResponse({"error":"Not found"},status=404)
    if member.role!="owner":
        return JsonResponse({"error":"Forbidden"},status=403)
    response=JsonResponse({"events":list(AuditEvent.objects.filter(organization_id=org_id).order_by("-created_at","-pk").values("action","target","actor_id","created_at")[:100])})
    response["Cache-Control"]="no-store"
    return response
