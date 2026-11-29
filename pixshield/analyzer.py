"""Transparent technical anomalies; never a fraud probability estimate."""
from decimal import Decimal, InvalidOperation
from .parser import PixFormatError, inspect

DISCLAIMER = ("A estrutura e o CRC16 não comprovam a identidade do recebedor. "
              "Um QR tecnicamente válido também pode ser fraudulento. "
              "Confirme o beneficiário por um canal independente antes de pagar.")

def analyze(payload):
    try:
        data = inspect(payload)
    except PixFormatError as exc:
        return {"status":"invalid","score":100,"details":{},"disclaimer":DISCLAIMER,
                "findings":[{"severity":"critical","code":"INVALID_FORMAT","message":str(exc)}]}
    d,tags=data["details"],data["tags"]
    findings=[]
    score=0
    def flag(points,code,message):
        nonlocal score
        score+=points
        findings.append({"severity":"warning","code":code,"message":message})
    if not d["crc_valid"]:
        flag(75,"CRC_MISMATCH","O CRC16 não corresponde ao conteúdo do código.")
    for tag in ("00","53","58","59","60"):
        if tags.count(tag)!=1:
            flag(20,"FIELD_"+tag,"Campo obrigatório ausente ou duplicado: "+tag)
    if d["country"]!="BR":
        flag(30,"COUNTRY","País declarado não é BR.")
    if d["currency"]!="986":
        flag(30,"CURRENCY","Moeda declarada não é BRL.")
    if d["pix_account_count"]!=1:
        flag(50,"PIX_ACCOUNT","Não foi identificada exatamente uma conta Pix oficial.")
    if d["amount"] is not None:
        try:
            amount=Decimal(d["amount"])
            if not amount.is_finite() or amount<=0 or amount.as_tuple().exponent < -2:
                raise InvalidOperation
        except InvalidOperation:
            flag(25,"AMOUNT","Valor declarado inválido.")
    if d["pix_key_present"] and d["dynamic_url_present"]:
        flag(15,"ACCOUNT_MODE","Chave e URL dinâmica informadas na mesma conta.")
    if not findings:
        findings.append({"severity":"info","code":"STRUCTURE_OK",
                         "message":"Nenhuma anomalia estrutural detectada. Isso não confirma a legitimidade da cobrança."})
    score=min(score,100)
    return {"status":"high" if score>=65 else "review" if score>=20 else "no_structural_warning",
            "score":score,"findings":findings,"details":d,"disclaimer":DISCLAIMER}
