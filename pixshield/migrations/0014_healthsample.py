from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("pixshield","0013_securityevent")]
    operations=[migrations.CreateModel(name="HealthSample",fields=[
        ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
        ("observed_at",models.DateTimeField(db_index=True)),
        ("healthy",models.BooleanField()),
        ("latency_ms",models.FloatField()),
    ])]
