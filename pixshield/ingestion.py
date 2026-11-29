from datetime import timedelta, datetime, timezone as utc_timezone
import re
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .integration import digest
from .commercial import identifier,KINDS,error
from .tenant import body
from .models import IntegrationKey,Organization,OrganizationQuota,CommercialTransaction,TransactionEvidence
from .evidence_integrity import record_digest,integrity_status
from .security_events import record

@csrf_exempt
@never_cache
@require_http_methods(["POST"])
def ingest(request):
    auth=request.headers.get("Authorization","")
    if not auth.startswith("Bearer ps_") or len(auth)!=53 or not auth.isascii():
        return error("Invalid credential",401)
    with transaction.atomic():
        candidate=IntegrationKey.objects.filter(digest=digest(auth[7:])).values("organization_id").first()
        if not candidate:
            return error("Invalid credential",401)
        Organization.objects.select_for_update().get(pk=candidate["organization_id"])
        key=IntegrationKey.objects.select_for_update().filter(digest=digest(auth[7:])).first()
        now=timezone.now()
        if not key:
            return error("Invalid credential",401)
        if not key.active or key.expires_at is None or key.expires_at<=now:
            record(key,"credential.revoked_attempt" if not key.active else "credential.expired","medium")
            return error("Invalid credential",401)
        if key.scope!="evidence_ingest":
            return error("Forbidden scope",403)
        quota,_=OrganizationQuota.objects.get_or_create(organization_id=key.organization_id)
        for obj in (key,quota):
            if not obj.window_start or now-obj.window_start>=timedelta(minutes=1):
                obj.window_start=now
                obj.window_count=0
        if key.window_count>=60 or quota.window_count>=300:
            record(key,"quota.credential" if key.window_count>=60 else "quota.organization","medium")
            response=error("Rate limit",429)
            response["Retry-After"]="60"
            return response
        quota.window_count+=1
        quota.save(update_fields=["window_start","window_count"])
        key.window_count+=1
        key.total_requests+=1
        key.save(update_fields=["window_start","window_count","total_requests"])
        try:
            data=body(request)
            required={"transaction_reference","amount_cents","ingestion_id","kind","source_reference","content_sha256"}
            if not required<=set(data) or set(data)-required-{"occurred_at"}:
                raise ValueError()
            occurred=None
            if data.get("occurred_at") is not None:
                value=data["occurred_at"]
                if not isinstance(value,str) or len(value)>40 or "T" not in value:
                    raise ValueError()
                occurred=datetime.fromisoformat(value.replace("Z","+00:00"))
                if timezone.is_naive(occurred):
                    raise ValueError()
                occurred=occurred.astimezone(utc_timezone.utc)
                if occurred.year<2000 or occurred>now:
                    raise ValueError()
            ref=identifier(data["transaction_reference"],120)
            event=identifier(data["ingestion_id"],120)
            source=identifier(data["source_reference"],160)
            amount=data["amount_cents"]
            kind=data["kind"]
            sha=data["content_sha256"]
            if type(amount) is not int or not 1<=amount<=2**63-1 or kind not in KINDS or not isinstance(sha,str) or not re.fullmatch("[a-f0-9]{64}",sha):
                raise ValueError()
        except (ValueError,RecursionError,OverflowError):
            return error("Invalid input",400)
        row,_=CommercialTransaction.objects.get_or_create(organization_id=key.organization_id,reference=ref,defaults={"amount_cents":amount})
        if row.amount_cents!=amount:
            return error("Transaction amount conflict",409)
        item=TransactionEvidence.objects.filter(commercial_transaction=row,ingestion_id=event).first()
        if item:
            if item.credential_id!=key.pk or (item.kind,item.source_reference,item.content_sha256,item.occurred_at)!=(kind,source,sha,occurred) or integrity_status(item)!="match":
                return error("Ingestion conflict",409)
            return JsonResponse({"id":item.pk,"transaction_id":row.pk,"verification":"unverified"},status=200)
        item=TransactionEvidence.objects.create(commercial_transaction=row,credential=key,ingestion_id=event,kind=kind,source_reference=source,content_sha256=sha,occurred_at=occurred)
        item.record_sha256=record_digest(item)
        item.save(update_fields=["record_sha256"])
        return JsonResponse({"id":item.pk,"transaction_id":row.pk,"verification":"unverified"},status=201)
