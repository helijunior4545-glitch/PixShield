import uuid
from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0006_automationpolicy")]
    operations=[migrations.CreateModel(name="ThreatIndicator",fields=[
        ("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
        ("domain",models.CharField(max_length=253)),
        ("source",models.CharField(max_length=160)),
        ("confidence",models.PositiveSmallIntegerField(default=50)),
        ("active",models.BooleanField(default=True)),
        ("expires_at",models.DateTimeField()),
        ("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization"))
    ],options={"constraints":[models.UniqueConstraint(fields=["organization","domain"],name="unique_org_domain")]})]
