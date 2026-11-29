import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0007_threatindicator"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Incident",fields=[("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),("status",models.CharField(default="open",max_length=12)),("created_at",models.DateTimeField(auto_now_add=True)),("closed_at",models.DateTimeField(blank=True,null=True)),("case",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,to="pixshield.case"))]),
        migrations.CreateModel(name="ResponseTask",fields=[("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),("title",models.CharField(max_length=160)),("completed",models.BooleanField(default=False)),("assignee",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),("incident",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.incident"))])
    ]
