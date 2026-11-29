from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0017_evidence_record_sha256")]
    operations=[
        migrations.AlterField(model_name="transactionevidence",name="actor",field=models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT,null=True,blank=True)),
        migrations.AddField(model_name="transactionevidence",name="credential",field=models.ForeignKey(to="pixshield.integrationkey",on_delete=django.db.models.deletion.PROTECT,null=True,blank=True)),
        migrations.AddField(model_name="transactionevidence",name="ingestion_id",field=models.CharField(max_length=120,null=True,blank=True)),
        migrations.AddConstraint(model_name="transactionevidence",constraint=models.UniqueConstraint(fields=["commercial_transaction","ingestion_id"],name="unique_evidence_ingestion")),
    ]
