from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
from .models import Membership

@require_GET
@never_cache
@ensure_csrf_cookie
def developer(request):
    memberships=(Membership.objects.filter(user=request.user,role="owner").select_related("organization").order_by("organization__name") if request.user.is_authenticated else [])
    return render(request,"pixshield/developer.html",{"memberships":memberships})
