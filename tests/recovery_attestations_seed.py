"""Synthetic fixtures for the disposable CI recovery drill only."""
import os
import uuid
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pixshield.models import Organization, CommercialTransaction, TransactionEvidence, VerificationSource, AttestationKey, EvidenceAttestation
from pixshield.evidence_integrity import record_digest
from pixshield.attestation_records import signed_payload

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("DATABASE_URL") != "postgresql://pixshield:ci-only@localhost:5432/pixshield":
    raise RuntimeError("Disposable CI database required")
with transaction.atomic():
    u=get_user_model().objects.get(username="ci-owner")
    o=Organization.objects.create(name="Recovery evidence fixture")
    t=CommercialTransaction.objects.create(organization=o,reference="recovery-fixture",amount_cents=100)
    e=TransactionEvidence.objects.create(commercial_transaction=t,actor=u,kind="payment",source_reference="fixture",content_sha256="a"*64)
    e.record_sha256=record_digest(e)
    e.save(update_fields=["record_sha256"])
    for ref,position in [("recovery-bank","confirm"),("recovery-provider","contradict")]:
        source=VerificationSource.objects.create(organization=o,actor=u,reference=ref,source_type="bank_record" if position=="confirm" else "payment_provider",evidence_kinds=["payment"])
        private=Ed25519PrivateKey.generate()
        key=AttestationKey.objects.create(source=source,public_key=private.public_key().public_bytes_raw().hex())
        nonce=uuid.uuid4()
        issued=timezone.now()
        signature=private.sign(signed_payload(source,e,position,nonce,issued)).hex()
        EvidenceAttestation.objects.create(key=key,evidence=e,nonce=nonce,issued_at=issued,position=position,signature=signature,record_sha256=e.record_sha256)
