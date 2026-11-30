from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0024_financial_dispute"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="DisputeWorkflow",fields=[
        ("dispute",models.OneToOneField(to="pixshield.financialdispute",on_delete=django.db.models.deletion.PROTECT,primary_key=True,serialize=False)),
        ("actor",models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT)),
        ("tasks",models.JSONField(default=dict)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
    ])]
