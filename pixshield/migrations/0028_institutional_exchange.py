from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0027_institutional_integration")]
    operations=[
        migrations.CreateModel(name="InstitutionalKey",fields=[
            ("integration",models.OneToOneField(primary_key=True,serialize=False,on_delete=django.db.models.deletion.PROTECT,to="pixshield.institutionalintegration")),
            ("public_key",models.CharField(max_length=64)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name="InstitutionalReceipt",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("event_id",models.CharField(max_length=120)),
            ("envelope",models.JSONField()),
            ("sha256",models.CharField(max_length=64)),
            ("signature",models.CharField(max_length=128)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("integration",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="pixshield.institutionalintegration")),
        ],options={"constraints":[models.UniqueConstraint(fields=("integration","event_id"),name="unique_institutional_event")]}),
    ]
