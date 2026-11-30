import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0023_attestation"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="FinancialDispute",fields=[
        ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
        ("reference",models.CharField(max_length=120)),
        ("claimant",models.CharField(max_length=12)),
        ("reason",models.CharField(max_length=32)),
        ("amount_cents",models.PositiveBigIntegerField()),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("actor",models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT)),
        ("commercial_transaction",models.ForeignKey(to="pixshield.commercialtransaction",on_delete=django.db.models.deletion.PROTECT)),
    ],options={"constraints":[models.UniqueConstraint(fields=["commercial_transaction","reference"],name="unique_financial_dispute_reference"),models.CheckConstraint(condition=models.Q(amount_cents__gt=0),name="financial_dispute_positive_amount")]})]
