import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from .analyzer import analyze
from .parser import sample

@ensure_csrf_cookie
def home(request):
    return render(request,"pixshield/home.html",{"sample":sample()})

@require_POST
def analyze_api(request):
    if request.content_type!="application/json":
        return JsonResponse({"error":"Use application/json"},status=415)
    if len(request.body)>4096:
        return JsonResponse({"error":"Requisição grande demais"},status=413)
    try:
        data=json.loads(request.body)
    except (ValueError,UnicodeDecodeError):
        return JsonResponse({"error":"JSON inválido"},status=400)
    if not isinstance(data,dict) or not isinstance(data.get("payload"),str):
        return JsonResponse({"error":"Campo payload de texto obrigatório"},status=400)
    return JsonResponse(analyze(data["payload"]))
