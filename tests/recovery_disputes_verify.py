from pixshield.models import FinancialDispute,DisputeWorkflow
d=FinancialDispute.objects.get(reference="browser-dispute",commercial_transaction__reference="browser-commercial")
w=DisputeWorkflow.objects.get(dispute=d)
assert d.amount_cents==10000 and d.claimant=="buyer" and d.reason=="non_delivery"
assert "human_review" in w.tasks and "collect:delivery" in w.tasks
assert all(t["status"]=="pending" for t in w.tasks.values())
assert all(dep in w.tasks for t in w.tasks.values() for dep in t["depends_on"])
print("RECOVERY_DISPUTE nonempty workflow verified")
