import json
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from .intelligence import investigate, simulate, RULES, scenarios

@ensure_csrf_cookie
def studio(request):
    return render(request,"pixshield/studio.html",{"rules":[{"code":r[0],"label":r[2],"points":r[1]} for r in RULES],"scenarios":scenarios()})

@require_POST
def studio_api(request):
    if request.content_type!="application/json":
        return JsonResponse({"error":"Use JSON"},status=415)
    if len(request.body)>32768:
        return JsonResponse({"error":"Limite excedido"},status=413)
    try:
        data=json.loads(request.body)
        if not isinstance(data,dict):
            raise ValueError("Objeto JSON obrigatório")
        if data.get("action")=="simulate":
            return JsonResponse({"scenarios":simulate(data.get("disabled",[]))})
        return JsonResponse(investigate(data.get("payload",""),data.get("message",""),data.get("url",""),data.get("disabled",[])))
    except (ValueError,UnicodeError) as exc:
        return JsonResponse({"error":str(exc)},status=400)
