from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import ensure_csrf_cookie
from .intelligence import investigate, RULES
from .tenant import body

# Hand-authored fixtures, not representative of real fraud prevalence.
FIXTURES=(
("Normal invoice","Pagamento da fatura mensal", "",False),
("Benign urgency","Urgente: confirme o horário da reunião","",False),
("Security education","Nunca envie sua senha","",False),
("Normal link","Confira o documento","https://example.invalid",False),
("Impersonation","Sou do banco. Envie sua senha. Não conte.","",True),
("Credential theft","Envie sua senha agora mesmo. Código SMS.","",True),
("Coercion","Urgente. Não avise. Central de segurança.","",True),
("Subtle fraud","Transfira para a nova conta combinada","",True),
("Ambiguous link","Confira o pagamento","http://example.invalid",True),
("Combined signals","Sou do banco. Urgente. Não conte.","http://example.invalid",True),
)

def evaluate(threshold=65,disabled=()):
    if type(threshold) is not int or not 1<=threshold<=100:
        raise ValueError("Invalid threshold")
    rows=[]
    counts=dict(tp=0,tn=0,fp=0,fn=0)
    for name,message,url,label in FIXTURES:
        report=investigate(message=message,url=url,disabled=disabled)["report"]
        predicted=report["score"]>=threshold
        counts[("tp" if predicted else "fn") if label else ("fp" if predicted else "tn")]+=1
        rows.append(dict(name=name,expected=label,predicted=predicted,score=report["score"],codes=[f["code"] for f in report["findings"]]))
    def ratio(a,b):
        return round(a/b,4) if b else None
    return dict(counts=counts,accuracy=ratio(counts["tp"]+counts["tn"],len(rows)),precision=ratio(counts["tp"],counts["tp"]+counts["fp"]),recall=ratio(counts["tp"],counts["tp"]+counts["fn"]),rows=rows,threshold=threshold)

@require_GET
@ensure_csrf_cookie
def lab(request):
    return render(request,"pixshield/lab.html",{"rules":RULES})

@require_POST
def lab_api(request):
    try:
        data=body(request)
        return JsonResponse({"baseline":evaluate(),"candidate":evaluate(data.get("threshold",65),data.get("disabled",[])),"disclaimer":"Hand-authored synthetic fixtures; not real-world accuracy."})
    except ValueError as e:
        return JsonResponse({"error":str(e)},status=400)
