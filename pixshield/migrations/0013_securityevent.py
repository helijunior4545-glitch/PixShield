from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0012_organizationquota")]
    operations=[migrations.CreateModel(name="SecurityEvent",fields=[
        ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
        ("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization")),
        ("credential_id",models.UUIDField()),
        ("kind",models.CharField(max_length=40)),
        ("severity",models.CharField(max_length=12)),
        ("bucket",models.DateTimeField()),
        ("count",models.PositiveBigIntegerField(default=1)),
    ],options={"constraints":[models.UniqueConstraint(fields=("organization","credential_id","kind","bucket"),name="unique_security_event_bucket")]})]
