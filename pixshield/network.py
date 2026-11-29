from collections import defaultdict
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .models import Membership,Investigation

def build(rows):
    nodes=[];edges=[];groups=defaultdict(list);scores={}
    for row in rows:
        report=row.evidence["report"]
        ident=str(row.pk);scores[ident]=report["score"]
        nodes.append({"id":ident,"kind":"investigation","label":ident[:8],"score":scores[ident]})
        for code in sorted({f["code"] for f in report.get("findings",[]) if f.get("severity")!="info"}):
            groups[("rule",code)].append(ident)
        for match in report.get("watchlist_matches",[]):
            groups[("watchlist",match["indicator_id"])].append(ident)
        if report.get("input_digest"):
            groups[("repeat",report["input_digest"])].append(ident)
    parent={i:i for i in scores}
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for index,((kind,key),ids) in enumerate(sorted(groups.items())):
        if len(ids)<2:
            continue
        node="group-"+str(index)
        nodes.append({"id":node,"kind":kind,"label":key if kind=="rule" else kind+" "+str(index),"count":len(ids)})
        edges.extend({"source":i,"target":node} for i in ids)
        # Generic rule matches are too weak to merge clusters.
        if kind!="rule":
            for i in ids[1:]:
                parent[root(i)]=root(ids[0])
    clusters=defaultdict(list)
    for i in scores:
        clusters[root(i)].append(i)
    return {"nodes":nodes,"edges":edges,"clusters":[{"investigations":ids,"count":len(ids),"high_score_count":sum(scores[i]>=65 for i in ids)} for ids in clusters.values() if len(ids)>1],"window":len(scores),"disclaimer":"Shared indicators and identical inputs do not prove common identity or fraud. Clusters exclude generic rule-only links."}

@require_GET
@never_cache
def network(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id).exists():
        return JsonResponse({"error":"Not found"},status=404)
    return JsonResponse(build(Investigation.objects.filter(organization_id=org_id).order_by("-created_at","pk")[:200]))

@require_GET
@never_cache
def network_page(request):
    memberships=Membership.objects.filter(user=request.user).select_related("organization").order_by("organization__name") if request.user.is_authenticated else []
    return render(request,"pixshield/network.html",{"memberships":memberships})
