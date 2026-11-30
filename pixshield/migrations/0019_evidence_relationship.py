import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0018_evidence_ingestion"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="EvidenceRelationship",fields=[
            ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
            ("relation",models.CharField(max_length=24)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("actor",models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT)),
            ("source",models.ForeignKey(to="pixshield.transactionevidence",on_delete=django.db.models.deletion.CASCADE,related_name="outgoing_relationships")),
            ("target",models.ForeignKey(to="pixshield.transactionevidence",on_delete=django.db.models.deletion.CASCADE,related_name="incoming_relationships")),
        ],options={"constraints":[models.UniqueConstraint(fields=["source","target","relation"],name="unique_evidence_relationship"),models.CheckConstraint(condition=~models.Q(source=models.F("target")),name="evidence_relationship_distinct")]}),
    ]
