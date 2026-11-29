from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[("pixshield","0003_auditevent")]
    operations=[migrations.CreateModel(name="LoginThrottle",fields=[("key",models.CharField(max_length=64,primary_key=True,serialize=False)),("attempts",models.PositiveIntegerField(default=0)),("expires_at",models.DateTimeField())])]
