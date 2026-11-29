from datetime import timedelta
from django.db.models import Avg, Count, Max, Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .models import HealthSample

def history_summary():
    qs=HealthSample.objects.filter(observed_at__gte=timezone.now()-timedelta(hours=24))
    stats=qs.aggregate(total=Count("id"),healthy_count=Count("id",filter=Q(healthy=True)),average_ms=Avg("latency_ms",filter=Q(healthy=True)),max_ms=Max("latency_ms",filter=Q(healthy=True)))
    stats["observed_success_pct"]=round(100*stats["healthy_count"]/stats["total"],2) if stats["total"] else None
    stats["samples"]=list(qs.order_by("-observed_at","-pk").values("observed_at","healthy","latency_ms")[:100])
    return stats

@never_cache
@require_GET
def history(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({"error":"Forbidden"},status=403)
    return JsonResponse(history_summary())
