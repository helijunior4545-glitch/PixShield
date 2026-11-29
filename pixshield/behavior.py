from collections import Counter, defaultdict
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .models import Membership, Investigation

@require_GET
def behavior(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id).exists():
        return JsonResponse({"error":"Not found"},status=404)
    rows=list(Investigation.objects.filter(organization_id=org_id).order_by("-created_at","pk")[:500])
    indicators=defaultdict(list)
    repeats=defaultdict(list)
    timeline=defaultdict(lambda:{"total":0,"high":0})
    alerts=[]
    for row in rows:
        report=row.evidence.get("report",{})
        ident=str(row.pk)
        score=report.get("score",0)
        day=row.created_at.date().isoformat()
        timeline[day]["total"]+=1
        timeline[day]["high"]+=int(score>=65)
        for code in sorted({f["code"] for f in report.get("findings",[]) if f.get("severity")!="info"}):
            indicators[code].append(ident)
        digest=report.get("input_digest")
        if digest:
            repeats[digest].append(ident)
        if score>=65:
            alerts.append({"id":ident,"score":score,"created_at":row.created_at.isoformat()})
    groups=[{"code":code,"count":len(ids),"investigations":ids} for code,ids in sorted(indicators.items(),key=lambda item:(-len(item[1]),item[0]))]
    response=JsonResponse({"window":len(rows),"limit":500,"indicators":groups,"repeated_inputs":[{"count":len(ids),"investigations":ids} for ids in repeats.values() if len(ids)>1],"timeline":[{"date":day,**counts} for day,counts in sorted(timeline.items())],"alerts":sorted(alerts,key=lambda a:-a["score"]),"disclaimer":"Shared indicators or identical inputs do not establish common identity or confirmed fraud. Latest 500 investigations only."})
    response["Cache-Control"]="no-store"
    return response
