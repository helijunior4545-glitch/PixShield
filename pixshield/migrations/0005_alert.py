import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0004_loginthrottle"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="Alert",fields=[
        ("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
        ("status",models.CharField(default="open",max_length=12)),
        ("resolution",models.CharField(blank=True,default="",max_length=500)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("updated_at",models.DateTimeField(auto_now=True)),
        ("investigation",models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,to="pixshield.investigation")),
        ("assignee",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
        ("case",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to="pixshield.case"))
    ])]
