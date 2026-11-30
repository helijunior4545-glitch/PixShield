import uuid
from django.conf import settings
from django.db import models

class Organization(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    name=models.CharField(max_length=120)

class Membership(models.Model):
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    role=models.CharField(max_length=12,choices=[("owner","Owner"),("analyst","Analyst"),("viewer","Viewer")])
    class Meta:
        constraints=[models.UniqueConstraint(fields=["organization","user"],name="unique_org_user")]

class Investigation(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    creator=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    evidence=models.JSONField()
    created_at=models.DateTimeField(auto_now_add=True)

class Case(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    title=models.CharField(max_length=160)
    status=models.CharField(max_length=12,default="open")
    investigations=models.ManyToManyField(Investigation,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)

class AuditEvent(models.Model):
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    action=models.CharField(max_length=40)
    target=models.CharField(max_length=64)
    created_at=models.DateTimeField(auto_now_add=True)

class LoginThrottle(models.Model):
    key=models.CharField(max_length=64,primary_key=True)
    attempts=models.PositiveIntegerField(default=0)
    expires_at=models.DateTimeField()

class Alert(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    investigation=models.OneToOneField(Investigation,on_delete=models.CASCADE)
    status=models.CharField(max_length=12,default="open")
    assignee=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL)
    resolution=models.CharField(max_length=500,blank=True,default="")
    case=models.ForeignKey(Case,null=True,blank=True,on_delete=models.SET_NULL)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)

class AutomationPolicy(models.Model):
    organization=models.OneToOneField(Organization,on_delete=models.CASCADE,primary_key=True)
    enabled=models.BooleanField(default=False)
    threshold=models.PositiveSmallIntegerField(default=65)
    escalate=models.BooleanField(default=False)
    sla_hours=models.PositiveSmallIntegerField(default=24)

class ThreatIndicator(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    domain=models.CharField(max_length=253)
    source=models.CharField(max_length=160)
    confidence=models.PositiveSmallIntegerField(default=50)
    active=models.BooleanField(default=True)
    expires_at=models.DateTimeField()
    class Meta:
        constraints=[models.UniqueConstraint(fields=["organization","domain"],name="unique_org_domain")]

class Incident(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    case=models.OneToOneField(Case,on_delete=models.CASCADE)
    status=models.CharField(max_length=12,default="open")
    created_at=models.DateTimeField(auto_now_add=True)
    closed_at=models.DateTimeField(null=True,blank=True)

class ResponseTask(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    incident=models.ForeignKey(Incident,on_delete=models.CASCADE)
    title=models.CharField(max_length=160)
    completed=models.BooleanField(default=False)
    assignee=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL)

class Decision(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    investigation=models.ForeignKey(Investigation,on_delete=models.CASCADE)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    snapshot=models.JSONField()
    created_at=models.DateTimeField(auto_now_add=True)

class IntegrationKey(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    label=models.CharField(max_length=120)
    digest=models.CharField(max_length=64,unique=True)
    scope=models.CharField(max_length=20,default="analyze")
    active=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)
    window_start=models.DateTimeField(null=True,blank=True)
    window_count=models.PositiveIntegerField(default=0)
    total_requests=models.PositiveBigIntegerField(default=0)
    expires_at=models.DateTimeField(null=True,blank=True)

class OrganizationQuota(models.Model):
    organization=models.OneToOneField(Organization,on_delete=models.CASCADE,primary_key=True)
    window_start=models.DateTimeField(null=True,blank=True)
    window_count=models.PositiveIntegerField(default=0)

class SecurityEvent(models.Model):
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    credential_id=models.UUIDField()
    kind=models.CharField(max_length=40)
    severity=models.CharField(max_length=12)
    bucket=models.DateTimeField()
    count=models.PositiveBigIntegerField(default=1)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["organization","credential_id","kind","bucket"],name="unique_security_event_bucket")]

class HealthSample(models.Model):
    observed_at=models.DateTimeField(db_index=True)
    healthy=models.BooleanField()
    latency_ms=models.FloatField()


class CommercialTransaction(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    reference=models.CharField(max_length=120)
    amount_cents=models.PositiveBigIntegerField()
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["organization","reference"],name="unique_commercial_reference")]

class TransactionEvidence(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    commercial_transaction=models.ForeignKey(CommercialTransaction,on_delete=models.CASCADE)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)
    kind=models.CharField(max_length=24)
    source_reference=models.CharField(max_length=160)
    content_sha256=models.CharField(max_length=64)
    created_at=models.DateTimeField(auto_now_add=True)
    occurred_at=models.DateTimeField(null=True,blank=True)
    record_sha256=models.CharField(max_length=64,blank=True,default="")
    credential=models.ForeignKey(IntegrationKey,on_delete=models.PROTECT,null=True,blank=True)
    ingestion_id=models.CharField(max_length=120,null=True,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["commercial_transaction","ingestion_id"],name="unique_evidence_ingestion")]


class EvidenceRelationship(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    source=models.ForeignKey(TransactionEvidence,on_delete=models.CASCADE,related_name="outgoing_relationships")
    target=models.ForeignKey(TransactionEvidence,on_delete=models.CASCADE,related_name="incoming_relationships")
    relation=models.CharField(max_length=24)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[
            models.UniqueConstraint(fields=["source","target","relation"],name="unique_evidence_relationship"),
            models.CheckConstraint(condition=~models.Q(source=models.F("target")),name="evidence_relationship_distinct"),
        ]


class EvidenceAmount(models.Model):
    evidence=models.OneToOneField(TransactionEvidence,on_delete=models.CASCADE,primary_key=True)
    amount_cents=models.PositiveBigIntegerField()
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)


class PartyDeclaration(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    commercial_transaction=models.ForeignKey(CommercialTransaction,on_delete=models.CASCADE)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    reference=models.CharField(max_length=120)
    party=models.CharField(max_length=12)
    topic=models.CharField(max_length=24)
    position=models.CharField(max_length=12)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["commercial_transaction","reference"],name="unique_party_declaration")]


class VerificationSource(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    reference=models.CharField(max_length=120)
    source_type=models.CharField(max_length=40)
    evidence_kinds=models.JSONField(default=list)
    revoked_at=models.DateTimeField(null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["organization","reference"],name="unique_verification_source")]


class AttestationKey(models.Model):
    source=models.OneToOneField(VerificationSource,on_delete=models.PROTECT)
    public_key=models.CharField(max_length=64)
    created_at=models.DateTimeField(auto_now_add=True)

class EvidenceAttestation(models.Model):
    key=models.ForeignKey(AttestationKey,on_delete=models.PROTECT)
    evidence=models.ForeignKey(TransactionEvidence,on_delete=models.PROTECT)
    nonce=models.UUIDField()
    issued_at=models.DateTimeField()
    position=models.CharField(max_length=12)
    signature=models.CharField(max_length=128)
    record_sha256=models.CharField(max_length=64)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["key","nonce"],name="unique_attestation_nonce")]


class FinancialDispute(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    commercial_transaction=models.ForeignKey(CommercialTransaction,on_delete=models.PROTECT)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    reference=models.CharField(max_length=120)
    claimant=models.CharField(max_length=12)
    reason=models.CharField(max_length=32)
    amount_cents=models.PositiveBigIntegerField()
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[
            models.UniqueConstraint(fields=["commercial_transaction","reference"],name="unique_financial_dispute_reference"),
            models.CheckConstraint(condition=models.Q(amount_cents__gt=0),name="financial_dispute_positive_amount"),
        ]


class DisputeWorkflow(models.Model):
    dispute=models.OneToOneField(FinancialDispute,on_delete=models.PROTECT,primary_key=True)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    tasks=models.JSONField(default=dict)
    created_at=models.DateTimeField(auto_now_add=True)


class DossierSnapshot(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    dispute=models.ForeignKey(FinancialDispute,on_delete=models.PROTECT)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    version=models.PositiveIntegerField()
    payload=models.JSONField()
    sha256=models.CharField(max_length=64)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["dispute","version"],name="unique_dossier_version")]


class InstitutionalIntegration(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    organization=models.ForeignKey(Organization,on_delete=models.PROTECT)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    reference=models.CharField(max_length=120)
    institution_type=models.CharField(max_length=32)
    scopes=models.JSONField(default=list)
    created_at=models.DateTimeField(auto_now_add=True)
    revoked_at=models.DateTimeField(null=True,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["organization","reference"],name="unique_institutional_integration")]


class InstitutionalKey(models.Model):
    integration=models.OneToOneField(InstitutionalIntegration,on_delete=models.PROTECT,primary_key=True)
    public_key=models.CharField(max_length=64)
    created_at=models.DateTimeField(auto_now_add=True)


class InstitutionalReceipt(models.Model):
    integration=models.ForeignKey(InstitutionalIntegration,on_delete=models.PROTECT)
    event_id=models.CharField(max_length=120)
    envelope=models.JSONField()
    sha256=models.CharField(max_length=64)
    signature=models.CharField(max_length=128)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["integration","event_id"],name="unique_institutional_event")]


class InstitutionalVerificationRequest(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    integration=models.ForeignKey(InstitutionalIntegration,on_delete=models.PROTECT)
    dispute=models.ForeignKey(FinancialDispute,on_delete=models.PROTECT)
    evidence=models.ForeignKey(TransactionEvidence,on_delete=models.PROTECT)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    receipt=models.ForeignKey(InstitutionalReceipt,on_delete=models.PROTECT,null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["integration","dispute","evidence"],name="unique_institutional_request")]
