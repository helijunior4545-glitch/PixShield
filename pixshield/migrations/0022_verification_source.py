import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0021_party_declaration"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="VerificationSource",fields=[
        ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
        ("reference",models.CharField(max_length=120)),
        ("source_type",models.CharField(max_length=40)),
        ("evidence_kinds",models.JSONField(default=list)),
        ("revoked_at",models.DateTimeField(null=True,blank=True)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("organization",models.ForeignKey(to="pixshield.organization",on_delete=django.db.models.deletion.CASCADE)),
        ("actor",models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT)),
    ],options={"constraints":[models.UniqueConstraint(fields=["organization","reference"],name="unique_verification_source")]})]
