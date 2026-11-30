import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0025_dispute_workflow"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="DossierSnapshot",fields=[
        ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
        ("version",models.PositiveIntegerField()),
        ("payload",models.JSONField()),
        ("sha256",models.CharField(max_length=64)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
        ("dispute",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="pixshield.financialdispute")),
    ],options={"constraints":[models.UniqueConstraint(fields=("dispute","version"),name="unique_dossier_version")]})]
