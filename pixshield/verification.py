import hmac
import re
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import ensure_csrf_cookie
from django.shortcuts import render
from .tenant import body
from .intelligence import digest

def verify(evidence):
    if not isinstance(evidence,dict) or not isinstance(evidence.get("report"),dict):
        raise ValueError("Relatório inválido")
    supplied=evidence.get("sha256")
    if not isinstance(supplied,str) or not re.fullmatch("[0-9a-f]{64}",supplied):
        raise ValueError("SHA-256 inválido")
    actual=digest(evidence["report"])
    return {"matches":hmac.compare_digest(actual,supplied),"computed_sha256":actual,"disclaimer":"Consistência do hash não comprova autoria, origem ou veracidade."}

@require_POST
def verify_api(request):
    try:
        return JsonResponse(verify(body(request)))
    except (ValueError,RecursionError) as e:
        return JsonResponse({"error":str(e)},status=400)

@require_GET
@ensure_csrf_cookie
def verification(request):
    return render(request,"pixshield/verification.html")
