import uuid
from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0028_institutional_exchange"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name="InstitutionalVerificationRequest",fields=[
        ("id",models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,serialize=False)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("integration",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="pixshield.institutionalintegration")),
        ("dispute",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="pixshield.financialdispute")),
        ("evidence",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="pixshield.transactionevidence")),
        ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
        ("receipt",models.ForeignKey(null=True,blank=True,on_delete=django.db.models.deletion.PROTECT,to="pixshield.institutionalreceipt")),
    ],options={"constraints":[models.UniqueConstraint(fields=("integration","dispute","evidence"),name="unique_institutional_request")]})]
