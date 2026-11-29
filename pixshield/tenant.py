import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import Organization, Membership, Investigation, AuditEvent
from .intelligence import investigate
from .throttle import reserve
from .policy import apply_policy
from .threat import enrich

def body(request):
    if request.content_type!="application/json" or len(request.body)>32768:
        raise ValueError("JSON obrigatório ou limite excedido")
    data=json.loads(request.body)
    if not isinstance(data,dict):
        raise ValueError("Objeto obrigatório")
    return data

@ensure_csrf_cookie
@require_http_methods(["GET","POST","DELETE"])
def session(request):
    if request.method=="POST":
        try:
            data=body(request)
            if not all(isinstance(data.get(k),str) for k in ("username","password")):
                raise ValueError("Credenciais inválidas")
            if len(data["username"])>150 or len(data["password"])>1024:
                raise ValueError("Credenciais inválidas")
            if not reserve(data["username"],request.META.get("REMOTE_ADDR","")):
                response=JsonResponse({"error":"Muitas tentativas. Tente novamente mais tarde."},status=429)
                response["Retry-After"]="600"
                return response
            user=authenticate(request,username=data["username"],password=data["password"])
        except ValueError:
            return JsonResponse({"error":"Credenciais inválidas"},status=400)
        if user is None:
            return JsonResponse({"error":"Credenciais inválidas"},status=401)
        login(request,user)
    elif request.method=="DELETE":
        logout(request)
    return JsonResponse({"authenticated":request.user.is_authenticated})

@require_http_methods(["GET","POST"])
def organizations(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Autenticação obrigatória"},status=401)
    if request.method=="POST":
        try:
            name=body(request).get("name")
            if not isinstance(name,str) or not name.strip() or len(name)>120:
                raise ValueError("Nome inválido")
        except ValueError as e:
            return JsonResponse({"error":str(e)},status=400)
        with transaction.atomic():
            org=Organization.objects.create(name=name.strip())
            Membership.objects.create(organization=org,user=request.user,role="owner")
            AuditEvent.objects.create(organization=org,actor=request.user,action="organization.create",target=str(org.pk))
        return JsonResponse({"id":str(org.id)},status=201)
    return JsonResponse({"organizations":list(Membership.objects.filter(user=request.user).values("organization_id","organization__name","role"))})

@require_http_methods(["GET","POST"])
def investigations(request,org_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Autenticação obrigatória"},status=401)
    membership=Membership.objects.filter(user=request.user,organization_id=org_id).first()
    if membership is None:
        return JsonResponse({"error":"Organização não encontrada"},status=404)
    if request.method=="GET":
        rows=Investigation.objects.filter(organization_id=org_id).order_by("-created_at")[:100]
        return JsonResponse({"investigations":[{"id":str(row.id),"evidence":row.evidence} for row in rows]})
    if membership.role not in ("owner","analyst"):
        return JsonResponse({"error":"Sem permissão"},status=403)
    try:
        data=body(request)
        evidence=investigate(data.get("payload",""),data.get("message",""),data.get("url",""),data.get("disabled",[]))
    except (ValueError,UnicodeError) as e:
        return JsonResponse({"error":str(e)},status=400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        evidence=enrich(org_id,data.get('url',''),evidence)
        row=Investigation.objects.create(organization_id=org_id,creator=request.user,evidence=evidence)
        AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="investigation.create",target=str(row.pk))
        apply_policy(row,request.user)
    return JsonResponse({"id":str(row.id),"evidence":evidence},status=201)
