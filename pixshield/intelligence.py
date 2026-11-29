"""Independent, deterministic investigation engine. No network calls."""
import hashlib
import json
import re
import unicodedata
from urllib.parse import urlsplit
from .analyzer import analyze
from .parser import sample

VERSION = "3.0"
RULES = (
    ("PRESSURE", 20, "Pressão para pagamento imediato", ("urgente", "agora mesmo", "ultimo aviso")),
    ("SECRECY", 25, "Pedido de sigilo", ("nao conte", "nao avise", "mantenha segredo")),
    ("CREDENTIALS", 40, "Solicitação de credenciais", ("envie sua senha", "codigo de autenticacao", "codigo sms")),
    ("ACCOUNT_CHANGE", 25, "Alteração solicitada de conta", ("nova conta", "nova chave pix", "mudamos a conta")),
    ("ADVANCE_FEE", 25, "Taxa antecipada para liberação", ("taxa de liberacao", "taxa antecipada", "pague para liberar")),
    ("REMOTE_ACCESS", 35, "Solicitação de acesso remoto", ("instale o acesso remoto", "compartilhe sua tela", "controle remoto")),
    ("IMPERSONATION", 20, "Alegação de autoridade", ("sou do banco", "central de seguranca", "suporte bancario")),
)

def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c))

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()

def investigate(payload="", message="", url="", disabled=()):
    if not all(isinstance(v,str) for v in (payload,message,url)):
        raise ValueError("Entradas devem ser texto")
    if len(payload)>2048 or len(message)>4000 or len(url)>2048:
        raise ValueError("Entrada acima do limite")
    if not any((payload,message,url)):
        raise ValueError("Informe pelo menos uma evidência")
    if not isinstance(disabled,(list,tuple)) or any(not isinstance(v,str) or v not in {r[0] for r in RULES} for v in disabled):
        raise ValueError("Regra desconhecida")
    findings=[]
    score=0
    if payload:
        report=analyze(payload)
        score=report["score"]
        findings.extend({**f,"source":"pix"} for f in report["findings"])
    normalized=normalize(message)
    for code,points,label,terms in RULES:
        if code not in disabled and any(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",normalized) for term in terms):
            score+=points
            findings.append({"code":code,"source":"message","severity":"warning","message":label,"points":points})
    if url:
        try:
            parsed=urlsplit(url)
            host=parsed.hostname
            if parsed.scheme not in ("http","https") or not host:
                raise ValueError()
            if any(part.startswith("xn--") for part in host.lower().split(".")):
                score+=15
                findings.append({"code":"PUNYCODE_HOST","source":"url","severity":"warning","message":"Domínio internacionalizado: confira a grafia","points":15})
            if parsed.scheme!="https":
                score+=15
                findings.append({"code":"NO_HTTPS","source":"url","severity":"warning","message":"Link sem HTTPS","points":15})
            if parsed.username is not None or parsed.password is not None:
                score+=30
                findings.append({"code":"URL_USERINFO","source":"url","severity":"warning","message":"Link contém credenciais ou identidade ambígua","points":30})
        except ValueError:
            score+=30
            findings.append({"code":"URL_INVALID","source":"url","severity":"warning","message":"Formato de link inválido","points":30})
    score=min(score,100)
    report={"version":VERSION,"score":score,"status":"high" if score>=65 else "review" if score>0 else "no_observed_warning","findings":findings,"disabled_rules":sorted(set(disabled)),"input_digest":digest([payload,message,url]),"disclaimer":"Indicador heurístico, não probabilidade de fraude. Não verifica identidade bancária nem reputação de domínios. Confirme o recebedor independentemente."}
    return {"report":report,"sha256":digest(report)}

def scenarios():
    return [
        {"name":"Código sintético íntegro","payload":sample(),"message":"","url":""},
        {"name":"Pressão e falsa central","payload":sample(),"message":"Sou do banco. Urgente, envie sua senha agora mesmo. Não conte.","url":"http://example.invalid"},
        {"name":"Código truncado","payload":"000201","message":"","url":""},
    ]

def simulate(disabled=()):
    return [{"name":s["name"],"baseline":investigate(s["payload"],s["message"],s["url"])["report"]["score"],"candidate":investigate(s["payload"],s["message"],s["url"],disabled)["report"]["score"]} for s in scenarios()]
