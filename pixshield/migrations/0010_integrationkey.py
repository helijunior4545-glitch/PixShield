import uuid
from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0009_decision")]
    operations=[migrations.CreateModel(name="IntegrationKey",fields=[("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),("label",models.CharField(max_length=120)),("digest",models.CharField(max_length=64,unique=True)),("scope",models.CharField(default="analyze",max_length=20)),("active",models.BooleanField(default=True)),("created_at",models.DateTimeField(auto_now_add=True)),("window_start",models.DateTimeField(blank=True,null=True)),("window_count",models.PositiveIntegerField(default=0)),("total_requests",models.PositiveBigIntegerField(default=0)),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization"))])]
