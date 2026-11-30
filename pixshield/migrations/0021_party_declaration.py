import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0020_evidence_amount"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="PartyDeclaration",fields=[
        ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
        ("reference",models.CharField(max_length=120)),
        ("party",models.CharField(max_length=12)),
        ("topic",models.CharField(max_length=24)),
        ("position",models.CharField(max_length=12)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("commercial_transaction",models.ForeignKey(to="pixshield.commercialtransaction",on_delete=django.db.models.deletion.CASCADE)),
        ("actor",models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT)),
    ],options={"constraints":[models.UniqueConstraint(fields=["commercial_transaction","reference"],name="unique_party_declaration")]})]
