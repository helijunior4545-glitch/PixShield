import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0026_dossier_snapshot"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="InstitutionalIntegration",fields=[
        ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
        ("reference",models.CharField(max_length=120)),
        ("institution_type",models.CharField(max_length=32)),
        ("scopes",models.JSONField(default=list)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("revoked_at",models.DateTimeField(null=True,blank=True)),
        ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
        ("organization",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="pixshield.organization")),
    ],options={"constraints":[models.UniqueConstraint(fields=("organization","reference"),name="unique_institutional_integration")]})]
