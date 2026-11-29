import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Organization",fields=[("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),("name",models.CharField(max_length=120))]),
        migrations.CreateModel(name="Membership",fields=[("id",models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name="ID")),("role",models.CharField(max_length=12,choices=[("owner","Owner"),("analyst","Analyst"),("viewer","Viewer")])),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization")),("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))]),
        migrations.AddConstraint(model_name="membership",constraint=models.UniqueConstraint(fields=("organization","user"),name="unique_org_user")),
        migrations.CreateModel(name="Investigation",fields=[("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),("evidence",models.JSONField()),("created_at",models.DateTimeField(auto_now_add=True)),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization")),("creator",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL))]),
    ]
