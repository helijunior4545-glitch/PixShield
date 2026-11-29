from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .models import SecurityEvent, Membership

def record(key,kind,severity):
    bucket=timezone.now().replace(second=0,microsecond=0)
    row,created=SecurityEvent.objects.get_or_create(organization_id=key.organization_id,credential_id=key.pk,kind=kind,bucket=bucket,defaults={"severity":severity})
    if not created:
        SecurityEvent.objects.filter(pk=row.pk).update(count=F("count")+1)

@never_cache
@require_GET
def events(request,org_id):
    if not request.user.is_authenticated:return JsonResponse({"error":"Authentication required"},status=401)
    member=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not member:return JsonResponse({"error":"Not found"},status=404)
    if member.role!="owner":return JsonResponse({"error":"Forbidden"},status=403)
    qs=SecurityEvent.objects.filter(organization_id=org_id)
    severity=request.GET.get("severity")
    kind=request.GET.get("kind")
    if severity:
        if severity not in ("info","medium","high"):return JsonResponse({"error":"Invalid severity"},status=400)
        qs=qs.filter(severity=severity)
    if kind:qs=qs.filter(kind=kind)
    return JsonResponse({"events":list(qs.order_by("-bucket","-pk").values("credential_id","kind","severity","bucket","count")[:200])})
