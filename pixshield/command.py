from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .models import Membership
@require_GET
@never_cache
def command(request):
    memberships=Membership.objects.filter(user=request.user).select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/command.html",{"memberships":memberships})
