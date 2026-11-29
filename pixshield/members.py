from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import Organization, Membership, AuditEvent
from .tenant import body

@require_http_methods(["GET","POST","DELETE"])
def members(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    with transaction.atomic():
        org=Organization.objects.select_for_update().filter(pk=org_id).first()
        member=Membership.objects.filter(organization_id=org_id,user=request.user).first()
        if not org or not member:
            return JsonResponse({"error":"Not found"},status=404)
        if member.role!="owner":
            return JsonResponse({"error":"Forbidden"},status=403)
        if request.method=="GET":
            return JsonResponse({"members":list(Membership.objects.filter(organization=org).values("user_id","user__username","role"))})
        try:
            data=body(request)
            username=data.get("username")
            if not isinstance(username,str) or not username or len(username)>150:
                raise ValueError("Invalid username")
            user=get_user_model().objects.filter(username=username,is_active=True).first()
            if not user or user.pk==request.user.pk:
                raise ValueError("Invalid target")
            target=Membership.objects.filter(organization=org,user=user).first()
            if target and target.role=="owner":
                raise ValueError("Owner changes require operator review")
            if request.method=="DELETE":
                if not target:
                    return JsonResponse({"error":"Not found"},status=404)
                target.delete()
                action="member.remove"
            else:
                role=data.get("role")
                if role not in ("analyst","viewer"):
                    raise ValueError("Invalid role")
                Membership.objects.update_or_create(organization=org,user=user,defaults={"role":role})
                action="member.set"
            AuditEvent.objects.create(organization=org,actor=request.user,action=action,target=str(user.pk))
            return JsonResponse({"ok":True})
        except ValueError as e:
            return JsonResponse({"error":str(e)},status=400)
