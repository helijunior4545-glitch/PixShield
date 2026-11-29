from time import monotonic
from django.db import connection, DatabaseError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

def database_probe():
    start=monotonic()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            healthy=cursor.fetchone()==(1,)
    except DatabaseError:
        healthy=False
    return healthy,round((monotonic()-start)*1000,2)

@never_cache
@require_GET
def live(request):
    return JsonResponse({"status":"alive"})

@never_cache
@require_GET
def ready(request):
    healthy,_=database_probe()
    return JsonResponse({"status":"ready" if healthy else "unavailable"},status=200 if healthy else 503)

@never_cache
@require_GET
def operations(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({"error":"Forbidden"},status=403)
    healthy,latency=database_probe()
    from .health_history import history_summary
    return render(request,"pixshield/operations.html",{"healthy":healthy,"latency":latency,"history":history_summary() if healthy else None},status=200 if healthy else 503)
