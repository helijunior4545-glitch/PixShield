from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

@require_GET
@ensure_csrf_cookie
def workspace(request):
    response=render(request,"pixshield/workspace.html")
    response["Cache-Control"]="no-store"
    response["Content-Security-Policy"]="default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    return response
