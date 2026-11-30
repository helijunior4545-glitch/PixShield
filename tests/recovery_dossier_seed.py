from django.test import Client
from pixshield.models import FinancialDispute
d=FinancialDispute.objects.get(reference="browser-dispute",commercial_transaction__reference="browser-commercial")
tx=d.commercial_transaction
c=Client(HTTP_HOST="localhost")
c.force_login(d.actor)
url=f"/api/organizations/{tx.organization_id}/commercial-transactions/{tx.pk}/disputes/{d.pk}/dossier/snapshots/"
for version in (1,2):
    response=c.post(url,{"action":"capture"},content_type="application/json")
    assert response.status_code==201, response.status_code
    assert response.json()["version"]==version
