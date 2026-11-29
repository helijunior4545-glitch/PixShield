from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from .models import Case, Membership, Investigation, AuditEvent
from .tenant import body

def serialize(case):
    return {"id":str(case.pk),"title":case.title,"status":case.status}

def graph(case):
    nodes=[]
    edges=[]
    seen=set()
    for inv in case.investigations.filter(organization_id=case.organization_id).order_by("pk")[:100]:
        key=str(inv.pk)
        nodes.append({"id":key,"type":"investigation"})
        for finding in inv.evidence.get("report",{}).get("findings",[]):
            code=finding["code"]
            node="rule:"+code
            if node not in seen:
                nodes.append({"id":node,"type":"finding","label":code})
                seen.add(node)
            edge={"source":key,"target":node}
            if edge not in edges:
                edges.append(edge)
    return {"nodes":nodes,"edges":edges,"disclaimer":"Shared rule findings are not proof of shared identity or fraud."}

@require_http_methods(["GET","POST","PATCH"])
def cases(request,org_id,case_id=None):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Authentication required"},status=401)
    member=Membership.objects.filter(organization_id=org_id,user=request.user).first()
    if not member:
        return JsonResponse({"error":"Not found"},status=404)
    if request.method=="GET":
        if case_id is None:
            return JsonResponse({"cases":[serialize(c) for c in Case.objects.filter(organization_id=org_id).order_by("-created_at")[:100]]})
        case=Case.objects.filter(organization_id=org_id,pk=case_id).first()
        return JsonResponse({**serialize(case),"graph":graph(case)}) if case else JsonResponse({"error":"Not found"},status=404)
    if member.role not in ("owner","analyst"):
        return JsonResponse({"error":"Forbidden"},status=403)
    try:
        data=body(request)
        with transaction.atomic():
            if request.method=="POST" and case_id is None:
                title=data.get("title")
                if not isinstance(title,str) or not title.strip() or len(title)>160:
                    raise ValueError("Invalid title")
                case=Case.objects.create(organization_id=org_id,title=title.strip())
                status=201
            elif request.method=="PATCH" and case_id:
                case=Case.objects.select_for_update().filter(organization_id=org_id,pk=case_id).first()
                if not case:
                    return JsonResponse({"error":"Not found"},status=404)
                state=data.get("status",case.status)
                if state not in ("open","review","closed"):
                    raise ValueError("Invalid status")
                case.status=state
                case.save(update_fields=["status"])
                status=200
            else:
                return JsonResponse({"error":"Invalid method"},status=405)
            ids=data.get("investigations",[])
            if not isinstance(ids,list) or len(ids)>100 or any(not isinstance(i,str) for i in ids):
                raise ValueError("Invalid investigations")
            rows=list(Investigation.objects.filter(organization_id=org_id,pk__in=ids))
            if len(rows)!=len(set(ids)):
                raise ValueError("Investigation not found")
            if "investigations" in data:
                case.investigations.set(rows)
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="case.create" if status==201 else "case.update",target=str(case.pk))
            return JsonResponse(serialize(case),status=status)
    except (ValueError,TypeError) as exc:
        return JsonResponse({"error":str(exc)},status=400)
    except Exception as exc:
        from django.core.exceptions import ValidationError
        if isinstance(exc,ValidationError):
            return JsonResponse({"error":"Invalid identifier"},status=400)
        raise
