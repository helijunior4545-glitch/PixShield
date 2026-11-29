from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0011_integrationkey_expires_at")]
    operations=[migrations.CreateModel(name="OrganizationQuota",fields=[
        ("organization",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,primary_key=True,serialize=False,to="pixshield.organization")),
        ("window_start",models.DateTimeField(blank=True,null=True)),
        ("window_count",models.PositiveIntegerField(default=0)),
    ])]
