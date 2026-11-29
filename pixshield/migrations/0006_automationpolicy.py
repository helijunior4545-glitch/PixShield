from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0005_alert")]
    operations=[migrations.CreateModel(name="AutomationPolicy",fields=[
        ("organization",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,primary_key=True,serialize=False,to="pixshield.organization")),
        ("enabled",models.BooleanField(default=False)),
        ("threshold",models.PositiveSmallIntegerField(default=65)),
        ("escalate",models.BooleanField(default=False)),
        ("sla_hours",models.PositiveSmallIntegerField(default=24))
    ])]
