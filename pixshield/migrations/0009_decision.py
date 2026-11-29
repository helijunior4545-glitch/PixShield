import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0008_incident_responsetask"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="Decision",fields=[("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),("snapshot",models.JSONField()),("created_at",models.DateTimeField(auto_now_add=True)),("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),("investigation",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.investigation"))])]
