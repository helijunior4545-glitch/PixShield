from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from django.shortcuts import render
from .commercial import access,error
from .models import FinancialDispute,DisputeWorkflow

def readiness(tasks):
    completed={k for k,t in tasks.items() if t["status"]=="completed"}
    pending=[k for k in tasks if k not in completed]
    ready=[k for k in pending if all(d in completed for d in tasks[k]["depends_on"])]
    return {"total":len(tasks),"completed":len(completed),"ready":ready,"blocked":[k for k in pending if k not in ready],"human_review_required":True,"conclusion":"inconclusive","funds_action":"none"}

@never_cache
@require_GET
def acceleration(request,org_id,transaction_id,dispute_id):
    denied=access(request,org_id)
    if denied is not None:return denied
    dispute=FinancialDispute.objects.filter(pk=dispute_id,commercial_transaction_id=transaction_id,commercial_transaction__organization_id=org_id).first()
    if dispute is None:return error("Contestação não encontrada",404)
    row=DisputeWorkflow.objects.filter(dispute=dispute).first()
    return JsonResponse({"initialized":row is not None,**readiness(row.tasks if row else {}),"target_hours":24,"target_is_guarantee":False})

@require_GET
def acceleration_page(request):
    return render(request,"pixshield/acceleration.html")
