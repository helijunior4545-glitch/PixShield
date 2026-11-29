from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import AutomationPolicy,Membership,Organization,Investigation,Alert,Case,AuditEvent

def config(org_id):
    p=AutomationPolicy.objects.filter(organization_id=org_id).first()
    return {k:getattr(p,k) if p else v for k,v in {"enabled":False,"threshold":65,"escalate":False,"sla_hours":24}.items()}

def validate(data,current):
    if set(data)-set(current):
        raise ValueError("Unknown policy field")
    p={**current,**data}
    if type(p["enabled"]) is not bool or type(p["escalate"]) is not bool or type(p["threshold"]) is not int or not 1<=p["threshold"]<=100 or type(p["sla_hours"]) is not int or not 1<=p["sla_hours"]<=720:
        raise ValueError("Invalid policy")
    return p

def apply_policy(row,actor):
    p=config(row.organization_id)
    if not p["enabled"] or row.evidence["report"]["score"]<p["threshold"]:
        return
    alert,created=Alert.objects.get_or_create(investigation=row)
    if not created:
        return
    AuditEvent.objects.create(organization_id=row.organization_id,actor=actor,action="alert.auto_create",target=str(alert.pk))
    if p["escalate"]:
        case=Case.objects.create(organization_id=row.organization_id,title="Automated alert "+str(alert.pk))
        case.investigations.add(row)
        alert.case=case
        alert.save()
        AuditEvent.objects.create(organization_id=row.organization_id,actor=actor,action="alert.auto_escalate",target=str(alert.pk))

@require_http_methods(["GET","PATCH","POST"])
def policy(request,org_id):
    from .tenant import body
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    m=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not m:
        return JsonResponse({"error":"Not found"},status=404)
    if m.role!="owner":
        return JsonResponse({"error":"Forbidden"},status=403)
    try:
        if request.method=="GET":
            response=JsonResponse(config(org_id))
        elif request.method=="POST":
            p=validate(body(request),config(org_id))
            rows=list(Investigation.objects.filter(organization_id=org_id).order_by("-created_at","pk")[:500])
            matched=sum(p["enabled"] and r.evidence["report"]["score"]>=p["threshold"] for r in rows)
            response=JsonResponse({"window":len(rows),"matched":matched,"would_escalate":matched if p["escalate"] else 0,"dry_run":True})
        else:
            with transaction.atomic():
                Organization.objects.select_for_update().get(pk=org_id)
                p=validate(body(request),config(org_id))
                AutomationPolicy.objects.update_or_create(organization_id=org_id,defaults=p)
                AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="policy.update",target=str(org_id))
            response=JsonResponse(p)
        response["Cache-Control"]="no-store"
        return response
    except ValueError as e:
        return JsonResponse({"error":str(e)},status=400)
