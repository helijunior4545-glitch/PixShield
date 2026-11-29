from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("pixshield","0015_commercial_evidence")]
    operations=[migrations.AddField(model_name="transactionevidence",name="occurred_at",field=models.DateTimeField(null=True,blank=True))]
