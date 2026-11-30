from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[("pixshield","0022_verification_source")]
    operations=[
        migrations.CreateModel(name="AttestationKey",fields=[
            ("id",models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name="ID")),
            ("public_key",models.CharField(max_length=64)),("created_at",models.DateTimeField(auto_now_add=True)),
            ("source",models.OneToOneField(to="pixshield.verificationsource",on_delete=django.db.models.deletion.PROTECT))]),
        migrations.CreateModel(name="EvidenceAttestation",fields=[
            ("id",models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name="ID")),
            ("nonce",models.UUIDField()),("issued_at",models.DateTimeField()),("position",models.CharField(max_length=12)),
            ("signature",models.CharField(max_length=128)),("record_sha256",models.CharField(max_length=64)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("key",models.ForeignKey(to="pixshield.attestationkey",on_delete=django.db.models.deletion.PROTECT)),
            ("evidence",models.ForeignKey(to="pixshield.transactionevidence",on_delete=django.db.models.deletion.PROTECT))],
            options={"constraints":[models.UniqueConstraint(fields=["key","nonce"],name="unique_attestation_nonce")]})]
