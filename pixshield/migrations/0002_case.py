import uuid
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[("pixshield","0001_initial")]
    operations=[migrations.CreateModel(name="Case",fields=[("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),("title",models.CharField(max_length=160)),("status",models.CharField(max_length=12,default="open")),("created_at",models.DateTimeField(auto_now_add=True)),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to="pixshield.organization")),("investigations",models.ManyToManyField(blank=True,to="pixshield.investigation"))])]
