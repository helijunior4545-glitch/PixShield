from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0019_evidence_relationship"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="EvidenceAmount",fields=[
        ("evidence",models.OneToOneField(to="pixshield.transactionevidence",on_delete=django.db.models.deletion.CASCADE,primary_key=True,serialize=False)),
        ("amount_cents",models.PositiveBigIntegerField()),
        ("actor",models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
    ])]
