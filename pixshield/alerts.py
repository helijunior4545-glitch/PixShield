from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import Alert,Membership,Investigation,Case,AuditEvent,Organization
from .tenant import body

def serialize(a):
    return {"id":str(a.pk),"investigation":str(a.investigation_id),"status":a.status,"assignee":a.assignee_id,"resolution":a.resolution,"case":str(a.case_id) if a.case_id else None,"score":a.investigation.evidence["report"]["score"],"created_at":a.created_at.isoformat(),"updated_at":a.updated_at.isoformat()}

@require_http_methods(["GET","POST","PATCH"])
def alerts(request,org_id,alert_id=None):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    member=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not member:
        return JsonResponse({"error":"Not found"},status=404)
    qs=Alert.objects.filter(investigation__organization_id=org_id).select_related("investigation")
    if request.method=="GET":
        response=JsonResponse({"alerts":[serialize(a) for a in qs.order_by("-created_at")[:100]]})
        response["Cache-Control"]="no-store"
        return response
    if member.role not in ("owner","analyst"):
        return JsonResponse({"error":"Forbidden"},status=403)
    try:
        data=body(request)
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=org_id)
            if request.method=="POST" and alert_id is None:
                row=Investigation.objects.filter(organization_id=org_id,pk=data.get("investigation")).first()
                if not row:
                    return JsonResponse({"error":"Not found"},status=404)
                if row.evidence["report"]["score"]<65:
                    raise ValueError("Investigation below alert threshold")
                a,created=Alert.objects.get_or_create(investigation=row)
                if created:
                    AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="alert.create",target=str(a.pk))
                return JsonResponse(serialize(a),status=201 if created else 200)
            if request.method!="PATCH" or alert_id is None:
                return JsonResponse({"error":"Invalid operation"},status=405)
            a=Alert.objects.select_for_update().filter(investigation__organization_id=org_id,pk=alert_id).first()
            if not a:
                return JsonResponse({"error":"Not found"},status=404)
            status=data.get("status",a.status)
            if status not in {"open","review","resolved"} or (a.status=="resolved" and status!="resolved"):
                raise ValueError("Invalid transition")
            resolution=data.get("resolution",a.resolution)
            if not isinstance(resolution,str) or len(resolution)>500 or (status=="resolved" and not resolution.strip()):
                raise ValueError("Resolution required or invalid")
            if "assignee" in data:
                uid=data["assignee"]
                if uid is not None and (type(uid) is not int or not Membership.objects.filter(organization_id=org_id,user_id=uid,user__is_active=True,role__in=["owner","analyst"]).exists()):
                    raise ValueError("Invalid assignee")
                a.assignee_id=uid
            if data.get("escalate") is True and not a.case_id:
                case=Case.objects.create(organization_id=org_id,title="Alert "+str(a.pk))
                case.investigations.add(a.investigation)
                a.case=case
            a.status=status
            a.resolution=resolution
            a.save()
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="alert.update",target=str(a.pk))
            return JsonResponse(serialize(a))
    except (ValueError,TypeError) as e:
        return JsonResponse({"error":str(e)},status=400)
    except Exception as e:
        from django.core.exceptions import ValidationError
        if isinstance(e,ValidationError):
            return JsonResponse({"error":"Invalid identifier"},status=400)
        raise
