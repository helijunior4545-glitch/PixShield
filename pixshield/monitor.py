from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.db.models import Count
from .models import Membership, Investigation, Case

@require_GET
def monitor(request, org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id).exists():
        return JsonResponse({"error":"Not found"},status=404)
    qs=Investigation.objects.filter(organization_id=org_id)
    recent=list(qs.order_by("-created_at","pk")[:100])
    alerts=[]
    for row in recent:
        report=row.evidence.get("report",{})
        if report.get("score",0)>=65:
            alerts.append({"id":str(row.pk),"score":report["score"],"created_at":row.created_at.isoformat(),"codes":[f["code"] for f in report.get("findings",[]) if f.get("severity")!="info"]})
    return JsonResponse({"investigations_total":qs.count(),"cases_by_status":list(Case.objects.filter(organization_id=org_id).values("status").annotate(count=Count("id")).order_by("status")),"alerts":alerts,"window":len(recent),"source":"persisted investigations","disclaimer":"Heuristic alerts, not verified fraud. Latest 100 investigations only."})

@require_GET
def guidance(request,org_id,investigation_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    if not Membership.objects.filter(user=request.user,organization_id=org_id).exists():
        return JsonResponse({"error":"Not found"},status=404)
    row=Investigation.objects.filter(organization_id=org_id,pk=investigation_id).first()
    if not row:
        return JsonResponse({"error":"Not found"},status=404)
    report=row.evidence.get("report",{})
    actions=["Confirme o beneficiário por canal independente antes de pagar."]
    codes={f["code"] for f in report.get("findings",[])}
    if "CRC_MISMATCH" in codes or "INVALID_FORMAT" in codes:
        actions.append("Solicite um novo código por canal confiável.")
    if codes.intersection({"PRESSURE","SECRECY","CREDENTIALS","IMPERSONATION"}):
        actions.append("Não compartilhe credenciais; contate a instituição por canal oficial.")
    if codes.intersection({"NO_HTTPS","URL_USERINFO","URL_INVALID"}):
        actions.append("Não abra o link suspeito; use o endereço oficial conhecido.")
    return JsonResponse({"mode":"deterministic","actions":actions,"codes":sorted(codes),"human_review_required":True})
