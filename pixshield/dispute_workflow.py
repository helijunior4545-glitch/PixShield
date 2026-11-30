from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from .commercial import access,error
from .tenant import body
from .models import FinancialDispute,DisputeWorkflow,Organization,Membership,AuditEvent
from .dispute_analysis import build_analysis
from .dispute_gaps import plan

def response(row,status=200):
    return JsonResponse({"initialized":row is not None,"tasks":list(row.tasks.values()) if row else [],
        "plan_frozen":row is not None,"conclusion":"inconclusive","funds_action":"none"},status=status)

@never_cache
@require_http_methods(["GET","POST"])
def workflow(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    scope=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).select_related("commercial_transaction")
    dispute=scope.first()
    if dispute is None:return error("Contestação não encontrada",404)
    if request.method=="GET":
        return response(DisputeWorkflow.objects.filter(dispute=dispute).first())
    try:
        data=body(request)
        if not isinstance(data,dict):raise ValueError()
        action=data.get("action")
        if action=="initialize":
            if set(data)!={"action"}:raise ValueError()
        elif action in ("assign","complete"):
            if set(data)!={"action","task_id","assignee_id" if action=="assign" else "note"}:raise ValueError()
            if not isinstance(data["task_id"],str) or len(data["task_id"])>100:raise ValueError()
            if action=="assign" and (type(data["assignee_id"]) is not int or not 1<=data["assignee_id"]<=2**63-1):raise ValueError()
            if action=="complete" and (not isinstance(data["note"],str) or not 1<=len(data["note"].strip())<=2000):raise ValueError()
        else:raise ValueError()
    except (ValueError,TypeError,RecursionError,OverflowError):
        return error("Ação inválida",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:return denied
        dispute=scope.first()
        if dispute is None:return error("Contestação não encontrada",404)
        row=DisputeWorkflow.objects.filter(dispute=dispute).first()
        if action=="initialize":
            if row:return response(row)
            analysis=build_analysis(dispute)
            if analysis["truncated"]:return error("Escopo incompleto: revisão necessária",409)
            tasks={t["id"]:{**t,"status":"pending","assignee_id":None} for t in plan(analysis)["tasks"]}
            row=DisputeWorkflow.objects.create(dispute=dispute,actor=request.user,tasks=tasks)
        else:
            if row is None:return error("Fluxo não inicializado",409)
            task=row.tasks.get(data["task_id"])
            if task is None:return error("Tarefa não encontrada",404)
            if task["status"]=="completed":return error("Tarefa concluída",409)
            if action=="assign":
                if not Membership.objects.filter(organization_id=org_id,user_id=data["assignee_id"],role__in=["owner","analyst"]).exists():return error("Responsável inválido",400)
                task["assignee_id"]=data["assignee_id"]
            else:
                if task["assignee_id"]!=request.user.pk:return error("Somente responsável pode concluir",403)
                if any(row.tasks[d]["status"]!="completed" for d in task["depends_on"]):return error("Dependências pendentes",409)
                task.update(status="completed",note=data["note"].strip(),completed_by=request.user.pk,completed_at=timezone.now().isoformat())
            row.save(update_fields=["tasks"])
        AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="dispute.workflow."+action,target=str(dispute.pk))
        return response(row,201 if action=="initialize" else 200)
