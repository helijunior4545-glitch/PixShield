import uuid
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .commercial import access,error
from .tenant import body
from .models import CommercialTransaction,TransactionEvidence,EvidenceRelationship,Organization,AuditEvent
from .evidence_integrity import integrity_status

RELATIONS={"payment_for":("payment","order"),"delivery_for":("delivery","order"),"refund_for":("refund","payment"),"dispute_for":("dispute","payment")}

@never_cache
@require_http_methods(["GET","POST"])
def relationships(request,org_id,transaction_id):
    denied=access(request,org_id)
    if denied is not None:
        return denied
    row=CommercialTransaction.objects.filter(pk=transaction_id,organization_id=org_id).first()
    if row is None:
        return error("Transação não encontrada",404)
    qs=EvidenceRelationship.objects.filter(source__commercial_transaction=row,target__commercial_transaction=row)
    def serialize(link):
        return {"id":str(link.pk),"source":str(link.source_id),"target":str(link.target_id),"relation":link.relation,"verification":"unverified",
            "integrity_conflict":any(integrity_status(item)=="mismatch" for item in (link.source,link.target))}
    if request.method=="GET":
        links=list(qs.select_related("source__commercial_transaction","target__commercial_transaction").order_by("created_at","id")[:501])
        return JsonResponse({"relationships":[serialize(link) for link in links[:500]],"truncated":len(links)>500,"conclusion":"inconclusive"})
    try:
        data=body(request)
        if set(data)!={"source","target","relation"} or not isinstance(data["relation"],str) or data["relation"] not in RELATIONS:
            raise ValueError()
        source,target=uuid.UUID(data["source"]),uuid.UUID(data["target"])
        if source==target:
            raise ValueError()
    except (ValueError,TypeError,AttributeError,RecursionError):
        return error("Invalid relationship",400)
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org_id)
        denied=access(request,org_id)
        if denied is not None:
            return denied
        items={item.pk:item for item in TransactionEvidence.objects.filter(commercial_transaction=row,pk__in=[source,target]).select_related("commercial_transaction")}
        if len(items)!=2:
            return error("Evidence not found",404)
        a,b=items[source],items[target]
        if (a.kind,b.kind)!=RELATIONS[data["relation"]]:
            return error("Invalid relationship categories",400)
        if any(integrity_status(item)=="mismatch" for item in (a,b)):
            return error("Evidence integrity conflict",409)
        link,created=qs.get_or_create(source=a,target=b,relation=data["relation"],defaults={"actor":request.user})
        if created:
            AuditEvent.objects.create(organization_id=org_id,actor=request.user,action="evidence.relationship",target=str(link.pk))
        return JsonResponse(serialize(link),status=201 if created else 200)
