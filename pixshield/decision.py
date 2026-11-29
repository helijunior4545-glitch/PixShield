from uuid import UUID
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import Membership,Investigation,Decision,AuditEvent,Organization
from .tenant import body
from .policy import config

def recommend(evidence,threshold):
    report=evidence["report"]
    score=report["score"]
    watch=bool(report.get("watchlist_matches"))
    recommendation="escalate" if score>=threshold else "review" if score or watch else "no_signal"
    return {"version":"1","score":score,"threshold":threshold,"watchlist_match":watch,"recommendation":recommendation,"findings":sorted({f["code"] for f in report.get("findings",[]) if f.get("severity")!="info"}),"evidence_sha256":evidence.get("sha256"),"disclaimer":"Human review required. No signal does not mean safe. No payment action is executed."}

@never_cache
@require_http_methods(["GET","POST"])
def decisions(request,org_id):
    if not request.user.is_authenticated:return JsonResponse({"error":"Authentication required"},status=401)
    member=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not member:return JsonResponse({"error":"Not found"},status=404)
    if request.method=="GET":
        return JsonResponse({"decisions":list(Decision.objects.filter(investigation__organization_id=org_id).order_by("-created_at","pk").values("id","investigation_id","snapshot","created_at")[:100])})
    if member.role not in ("owner","analyst"):return JsonResponse({"error":"Forbidden"},status=403)
    try:
        data=body(request)
        mode=data.get("mode","preview")
        if mode not in ("preview","record"):raise ValueError("Invalid mode")
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=org_id)
            row=Investigation.objects.filter(organization_id=org_id,pk=UUID(str(data.get("investigation_id")))).first()
            if not row:return JsonResponse({"error":"Not found"},status=404)
            threshold=config(org_id)["threshold"]
            if mode=="preview":threshold=data.get("threshold",threshold)
            if type(threshold) is not int or not 1<=threshold<=100:raise ValueError("Invalid threshold")
            result=recommend(row.evidence,threshold)
            if mode=="preview":return JsonResponse(result)
            outcome=data.get("outcome")
            reason=data.get("reason")
            if outcome not in ("escalate","review","no_signal") or not isinstance(reason,str) or not reason.strip() or len(reason)>500:raise ValueError("Outcome and reason required")
            result.update(outcome=outcome,reason=reason.strip(),override=outcome!=result["recommendation"])
            decision=Decision.objects.create(investigation=row,actor=request.user,snapshot=result)
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="decision.record",target=str(decision.pk))
            return JsonResponse({"id":str(decision.pk),"snapshot":result},status=201)
    except (ValueError,TypeError) as e:return JsonResponse({"error":str(e)},status=400)
