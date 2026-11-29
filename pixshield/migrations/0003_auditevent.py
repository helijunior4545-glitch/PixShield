from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0002_case"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="AuditEvent",fields=[("id",models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name="ID")),("action",models.CharField(max_length=40)),("target",models.CharField(max_length=64)),("created_at",models.DateTimeField(auto_now_add=True)),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization")),("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL))])]
