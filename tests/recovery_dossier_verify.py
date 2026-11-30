from pixshield.models import DossierSnapshot
from pixshield.dossier_snapshots import digest
rows=list(DossierSnapshot.objects.filter(dispute__reference="browser-dispute",dispute__commercial_transaction__reference="browser-commercial").order_by("version"))
assert [r.version for r in rows]==[1,2]
for r in rows:
    assert r.sha256==digest(r.payload)
    assert r.payload["claim"]["amount_cents"]=="10000"
    print("RECOVERY_DOSSIER",r.pk,r.version,r.sha256)
