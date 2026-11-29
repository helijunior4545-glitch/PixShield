from uuid import UUID
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import Membership,Organization,Case,Incident,ResponseTask,AuditEvent
from .tenant import body

PLAYBOOK=("Preservar evidências e verificar contexto","Confirmar informações por canal independente","Avaliar medidas de contenção com responsável autorizado","Documentar conclusão e comunicar responsáveis")

def serialize(row):
    tasks=list(row.responsetask_set.order_by("title","pk").values("id","title","completed","assignee_id"))
    return {"id":str(row.pk),"case_id":str(row.case_id),"status":row.status,"created_at":row.created_at,"closed_at":row.closed_at,"tasks":tasks,"duration_seconds":(row.closed_at-row.created_at).total_seconds() if row.closed_at else None}

@never_cache
@require_http_methods(["GET","POST","PATCH"])
def incidents(request,org_id,incident_id=None):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    m=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not m:
        return JsonResponse({"error":"Not found"},status=404)
    qs=Incident.objects.filter(case__organization_id=org_id)
    if request.method=="GET":
        if incident_id:
            row=qs.filter(pk=incident_id).first()
            if not row:return JsonResponse({"error":"Not found"},status=404)
            result=serialize(row)
            targets=[str(row.pk)]+[str(t["id"]) for t in result["tasks"]]
            result["timeline"]=list(AuditEvent.objects.filter(organization_id=org_id,target__in=targets,action__startswith="incident.").order_by("created_at","pk").values("action","target","created_at")[:500])
            result["investigations"]=list(row.case.investigations.filter(organization_id=org_id).values_list("id",flat=True)[:100])
            return JsonResponse(result)
        return JsonResponse({"incidents":[serialize(row) for row in qs.order_by("-created_at")[:100]]})
    if m.role not in ("owner","analyst"):
        return JsonResponse({"error":"Forbidden"},status=403)
    try:
        data=body(request)
        with transaction.atomic():
            Organization.objects.select_for_update().get(pk=org_id)
            if request.method=="POST" and incident_id is None:
                case=Case.objects.filter(organization_id=org_id,pk=UUID(str(data.get("case_id")))).first()
                if not case:return JsonResponse({"error":"Not found"},status=404)
                row,created=Incident.objects.get_or_create(case=case)
                if created:
                    ResponseTask.objects.bulk_create([ResponseTask(incident=row,title=t) for t in PLAYBOOK])
                    AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="incident.create",target=str(row.pk))
                return JsonResponse(serialize(row),status=201 if created else 200)
            if request.method!="PATCH" or not incident_id:
                return JsonResponse({"error":"Invalid operation"},status=405)
            row=qs.select_for_update().filter(pk=incident_id).first()
            if not row:return JsonResponse({"error":"Not found"},status=404)
            if row.status=="closed":return JsonResponse({"error":"Incident closed"},status=409)
            if "task_id" in data:
                task=ResponseTask.objects.filter(incident=row,pk=UUID(str(data["task_id"]))).first()
                if not task:return JsonResponse({"error":"Not found"},status=404)
                if "completed" in data:
                    if type(data["completed"]) is not bool:raise ValueError("Invalid completion")
                    task.completed=data["completed"]
                if "assignee_id" in data:
                    uid=data["assignee_id"]
                    if uid is not None and (type(uid) is not int or not Membership.objects.filter(organization_id=org_id,user_id=uid,user__is_active=True,role__in=["owner","analyst"]).exists()):raise ValueError("Invalid assignee")
                    task.assignee_id=uid
                task.save()
                action="incident.task_update";target=str(task.pk)
            else:
                status=data.get("status")
                if status not in ("responding","closed"):raise ValueError("Invalid status")
                if status=="closed":
                    if row.responsetask_set.filter(completed=False).exists():return JsonResponse({"error":"Complete all tasks first"},status=409)
                    row.closed_at=timezone.now()
                row.status=status;row.save()
                action="incident."+status;target=str(row.pk)
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action=action,target=target)
            return JsonResponse(serialize(row))
    except (ValueError,TypeError) as e:
        return JsonResponse({"error":str(e)},status=400)
