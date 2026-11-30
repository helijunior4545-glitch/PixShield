from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error,identifier
from .tenant import body
from .models import CommercialTransaction,PartyDeclaration,Organization,AuditEvent

PARTIES=("buyer","seller")
TOPICS=("order_authorized","payment_made","delivery_received","refund_received","terms_agreed")
POSITIONS=("affirm","deny","unknown")

@never_cache
@require_http_methods(["GET","POST"])
def declarations(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if row is None:
        return error("Transaction not found",404)
    qs=PartyDeclaration.objects.filter(commercial_transaction=row)
    def serialize(item):
        return {"id":str(item.pk),"reference":item.reference,"party":item.party,"topic":item.topic,"position":item.position,"created_at":item.created_at,"party_identity":"unverified","attribution":"operator_recorded"}
    if request.method=="GET":
        items=list(qs.order_by("created_at","id")[:501])
        truncated=len(items)>500
        return JsonResponse(summarize_declarations(items[:500],truncated))
    try:
        data=body(request)
        if set(data)!={"reference","party","topic","position"}:
            raise ValueError()
        ref=identifier(data["reference"],120)
        party,topic,position=data["party"],data["topic"],data["position"]
        if party not in PARTIES or topic not in TOPICS or position not in POSITIONS:
            raise ValueError()
    except (ValueError,RecursionError):
        return error("Invalid declaration",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:
            return denied
        item,created=qs.get_or_create(commercial_transaction=row,reference=ref,defaults={"party":party,"topic":topic,"position":position,"actor":request.user})
        if (item.party,item.topic,item.position)!=(party,topic,position):
            return error("Declaration reference conflict",409)
        if created:
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="party.declaration",target=str(item.pk))
        return JsonResponse(serialize(item),status=201 if created else 200)

def summarize_declarations(items,truncated=False):
    def serialize(item):
        return {"id":str(item.pk),"reference":item.reference,"party":item.party,"topic":item.topic,"position":item.position,"created_at":item.created_at,"party_identity":"unverified","attribution":"operator_recorded"}
    summaries=[]
    for topic in TOPICS:
        positions={party:sorted({item.position for item in items[:500] if item.topic==topic and item.party==party}) for party in PARTIES}
        buyer,seller=map(set,(positions["buyer"],positions["seller"]))
        conflict=("affirm" in buyer and "deny" in seller) or ("deny" in buyer and "affirm" in seller)
        internal=[party for party in PARTIES if {"affirm","deny"}<=set(positions[party])]
        summaries.append({"topic":topic,"positions":positions,"cross_party_conflict":conflict,"internal_conflict_parties":internal,
            "missing_parties":None if truncated else [party for party in PARTIES if not positions[party]]})
    return {"declarations":[serialize(item) for item in items[:500]],"topics":summaries,"truncated":truncated,"conclusion":"inconclusive","disclaimer":"Versões atribuídas por operadores, não depoimentos autenticados das partes. Divergência não comprova fraude."}
