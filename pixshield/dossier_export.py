import io
import json
from xml.sax.saxutils import escape
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from .commercial import access,error
from .models import DossierSnapshot
from .dossier_snapshots import serialize,canonical

def pdf_document(data):
    p=data["payload"]
    out=io.BytesIO()
    styles=getSampleStyleSheet()
    styles["BodyText"].fontSize=9
    styles["BodyText"].leading=13
    styles["BodyText"].splitLongWords=True
    story=[]
    def line(value,style="BodyText"):
        story.append(Paragraph(escape(str(value)),styles[style]))
    def section(title,value):
        line(title,"Heading2")
        # Each scalar or bounded list item is independently flowable.
        def walk(v,path=""):
            if isinstance(v,dict) and v:
                for k,x in sorted(v.items()):walk(x,path+" / "+k if path else k)
            elif isinstance(v,list) and v:
                for n,x in enumerate(v,1):walk(x,path+" / "+str(n))
            else:line(path+": "+json.dumps(v,ensure_ascii=True))
        walk(value)
        story.append(Spacer(1,8))
    line("PixShield | Financial investigation","Title")
    line("CONFIDENTIAL - Captured draft, not a bank decision")
    line("Snapshot: "+data["id"]+" | Version: "+str(data["version"]))
    line("Captured: "+str(data["created_at"]))
    line("Payload SHA-256: "+data["sha256"])
    line("Hash verifies stored JSON only; no signature or external anchor.")
    line("No determination of fraud, liability or funds action.")
    section("Scope and claim",{k:p[k] for k in ("organization_id","transaction_id","dispute_id","claim","coverage","conclusion","funds_action","disclaimer")})
    section("Analysis",p["analysis"])
    section("Evidence manifest",p["manifest"])
    section("Contradiction engines",p["contradictions"])
    section("Signal traceability",p["traceability"])
    section("Suggested investigation plan",p["suggested_plan"])
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
        canvas.line(42,38,A4[0]-42,38)
        canvas.setFont("Helvetica",8)
        canvas.drawString(42,25,"PixShield | Confidential | Draft")
        canvas.drawRightString(A4[0]-42,25,str(doc.page))
    SimpleDocTemplate(out,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=42,bottomMargin=50).build(story,onFirstPage=footer,onLaterPages=footer)
    return out.getvalue()

@never_cache
@require_GET
def export_snapshot(request,org_id,transaction_id,dispute_id,snapshot_id,format):
    denied=access(request,org_id)
    if denied is not None:return denied
    if format not in ("json","pdf"):return error("Formato inválido",404)
    row=DossierSnapshot.objects.filter(pk=snapshot_id,dispute_id=dispute_id,dispute__commercial_transaction_id=transaction_id,dispute__commercial_transaction__organization_id=org_id).first()
    if row is None:return error("Dossiê não encontrado",404)
    data=serialize(row,True)
    if data["integrity"]!="match":return error("Conflito de integridade",409)
    # JSON is the authoritative machine-readable snapshot; PDF is a rendering.
    if format=="json":
        content=canonical(data).encode("ascii")
        mime="application/json"
    else:
        content=pdf_document(data)
        mime="application/pdf"
    response=HttpResponse(content,content_type=mime)
    response["Content-Disposition"]=f'attachment; filename="pixshield-{row.pk}-v{row.version}.{format}"'
    response["X-Content-Type-Options"]="nosniff"
    return response
