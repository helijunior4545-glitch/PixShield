import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0014_healthsample"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="CommercialTransaction",fields=[
            ("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
            ("reference",models.CharField(max_length=120)),
            ("amount_cents",models.PositiveBigIntegerField()),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization")),
        ],options={"constraints":[models.UniqueConstraint(fields=["organization","reference"],name="unique_commercial_reference")]}),
        migrations.CreateModel(name="TransactionEvidence",fields=[
            ("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
            ("kind",models.CharField(max_length=24)),
            ("source_reference",models.CharField(max_length=160)),
            ("content_sha256",models.CharField(max_length=64)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("commercial_transaction",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.commercialtransaction")),
        ]),
    ]
