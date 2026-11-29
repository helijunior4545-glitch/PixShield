from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .models import Membership

@never_cache
@require_GET
def security_center(request):
    memberships=Membership.objects.filter(user=request.user,role="owner").select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/security_center.html",{"memberships":memberships})
