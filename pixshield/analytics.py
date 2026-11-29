from collections import Counter,defaultdict
from datetime import timedelta
from django.utils import timezone
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .models import Membership,Investigation,Alert,AuditEvent

@require_GET
@never_cache
def analytics(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id).exists():
        return JsonResponse({"error":"Not found"},status=404)
    try:
        days=int(request.GET.get("days","30"))
        if days not in (7,30,90): raise ValueError()
    except ValueError:
        return JsonResponse({"error":"Invalid period"},status=400)
    end=timezone.now();start=end-timedelta(days=days)
    qs=Investigation.objects.filter(organization_id=org_id,created_at__gte=start,created_at__lte=end)
    rows=list(qs.order_by("-created_at","pk")[:1000])
    distribution={"zero":0,"review":0,"high":0};trend=defaultdict(lambda:{"total":0,"high":0});rules=Counter()
    for row in rows:
        report=row.evidence["report"];score=report["score"]
        distribution["high" if score>=65 else "review" if score else "zero"]+=1
        day=trend[row.created_at.date().isoformat()];day["total"]+=1;day["high"]+=int(score>=65)
        rules.update({f["code"] for f in report.get("findings",[]) if f.get("severity")!="info"})
    alerts=Alert.objects.filter(investigation__organization_id=org_id,created_at__gte=start,created_at__lte=end)
    statuses=Counter(alerts.values_list("status",flat=True))
    total=sum(statuses.values())
    auto=Counter(AuditEvent.objects.filter(organization_id=org_id,created_at__gte=start,created_at__lte=end,action__in=["alert.auto_create","alert.auto_escalate"]).values_list("action",flat=True))
    data={"days":days,"start":start.isoformat(),"end":end.isoformat(),"investigations":len(rows),"investigation_total":qs.count(),"distribution":distribution,"trend":[{"date":k,**v} for k,v in sorted(trend.items())],"rules":[{"code":k,"count":v} for k,v in rules.most_common(20)],"alerts":{"total":total,"open":statuses["open"],"review":statuses["review"],"resolved":statuses["resolved"],"resolved_share":round(statuses["resolved"]/total,4) if total else None},"automation":{"created":auto["alert.auto_create"],"escalated":auto["alert.auto_escalate"]},"disclaimer":"Heuristic scores, not fraud probabilities. Investigation analysis limited to latest 1000 in period. Alert status is current, not historical; automation counts audit events."}
    response=JsonResponse(data)
    if request.GET.get("download")=="1":response["Content-Disposition"]='attachment; filename="pixshield-analytics.json"'
    return response

@require_GET
@never_cache
def analytics_page(request):
    memberships=Membership.objects.filter(user=request.user).select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/analytics.html",{"memberships":memberships})
