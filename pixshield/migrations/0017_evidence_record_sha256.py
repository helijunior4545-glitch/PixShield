from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("pixshield","0016_evidence_occurred_at")]
    operations=[migrations.AddField(model_name="transactionevidence",name="record_sha256",field=models.CharField(max_length=64,blank=True,default=""))]
