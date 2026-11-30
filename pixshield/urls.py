from django.urls import path
from .views import home, analyze_api
from .studio import studio, studio_api
from .overview import overview
from django.views.generic import RedirectView
urlpatterns = [path("",overview,name="pixshield_home"),path("studio/",studio,name="pixshield_studio"),path("inspector/",home),path("api/analyze/",analyze_api),path("api/studio/",studio_api)]

from . import tenant
urlpatterns += [path("api/session/",tenant.session),path("api/organizations/",tenant.organizations),path("api/organizations/<uuid:org_id>/investigations/",tenant.investigations)]

from .cases import cases
urlpatterns += [path("api/organizations/<uuid:org_id>/cases/",cases),path("api/organizations/<uuid:org_id>/cases/<uuid:case_id>/",cases)]

from .monitor import monitor, guidance
urlpatterns += [path("api/organizations/<uuid:org_id>/monitor/",monitor),path("api/organizations/<uuid:org_id>/investigations/<uuid:investigation_id>/guidance/",guidance)]

from .workspace import workspace
urlpatterns += [path("workspace/",workspace)]

from .audit import audit
urlpatterns += [path("api/organizations/<uuid:org_id>/audit/",audit)]

from .members import members
urlpatterns += [path("api/organizations/<uuid:org_id>/members/",members)]

from .lab import lab,lab_api
urlpatterns += [path("lab/",lab),path("api/lab/",lab_api)]

from .overview import overview
urlpatterns += [path("overview/",RedirectView.as_view(pattern_name="pixshield_home", permanent=False))]

from .verification import verification,verify_api
urlpatterns += [path("verify/",verification),path("api/verify/",verify_api)]

from .behavior import behavior
urlpatterns += [path("api/organizations/<uuid:org_id>/behavior/",behavior)]

from .command import command
urlpatterns += [path("command/",command)]

from .alerts import alerts
urlpatterns += [path("api/organizations/<uuid:org_id>/alerts/",alerts),path("api/organizations/<uuid:org_id>/alerts/<uuid:alert_id>/",alerts)]

from .soc import soc,assignees
urlpatterns += [path("soc/",soc),path("api/organizations/<uuid:org_id>/assignees/",assignees)]

from .policy import policy
urlpatterns += [path("api/organizations/<uuid:org_id>/policy/",policy)]

from .automation import automation,operational_policy,decisions
urlpatterns += [path("automation/",automation),path("api/organizations/<uuid:org_id>/operational-policy/",operational_policy),path("api/organizations/<uuid:org_id>/decisions/",decisions)]

from .threat import indicators
urlpatterns += [path("api/organizations/<uuid:org_id>/indicators/",indicators),path("api/organizations/<uuid:org_id>/indicators/<uuid:indicator_id>/",indicators)]

from .watchlist import watchlist,bulk
urlpatterns += [path("watchlist/",watchlist),path("api/organizations/<uuid:org_id>/indicator-import/",bulk)]

from .network import network,network_page
urlpatterns += [path("network/",network_page),path("api/organizations/<uuid:org_id>/network/",network)]

from .analytics import analytics,analytics_page
urlpatterns += [path("analytics/",analytics_page),path("api/organizations/<uuid:org_id>/analytics/",analytics)]

from .incidents import incidents
urlpatterns += [path("api/organizations/<uuid:org_id>/incidents/",incidents),path("api/organizations/<uuid:org_id>/incidents/<uuid:incident_id>/",incidents)]

from .incident_studio import studio as incident_studio
urlpatterns += [path("incidents/",incident_studio)]

from .decision import decisions as decision_records
urlpatterns += [path("api/organizations/<uuid:org_id>/decision-records/",decision_records)]

from .decision_studio import studio as decision_studio
urlpatterns += [path("decisions/",decision_studio)]

from .integration import credentials,external_analyze
urlpatterns += [path("api/organizations/<uuid:org_id>/credentials/",credentials),path("api/organizations/<uuid:org_id>/credentials/<uuid:key_id>/",credentials),path("api/v1/analyze/",external_analyze)]

from .developer import developer
urlpatterns += [path("developer/",developer)]

from .security_events import events
urlpatterns += [path("api/organizations/<uuid:org_id>/security-events/",events)]

from .security_center import security_center
urlpatterns += [path("security/",security_center)]

from .health import live,ready,operations
urlpatterns += [path('health/live/',live),path('health/ready/',ready),path('operations/',operations)]

from .health_history import history
urlpatterns += [path('api/operations/history/',history)]

from .commercial import commercial_transactions,evidence as commercial_evidence
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/",commercial_transactions),path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/evidence/",commercial_evidence)]

from .commercial import timeline
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/timeline/",timeline)]

from .commercial import integrity
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/evidence/<uuid:evidence_id>/integrity/",integrity)]

from .evidence_trust import trust
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/trust/",trust)]

from .correlation import correlation
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/correlation/",correlation)]

from .ingestion import ingest
urlpatterns += [path("api/v1/evidence/",ingest)]

from .lifecycle import lifecycle
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/lifecycle/",lifecycle)]

from .relationships import relationships
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/relationships/",relationships)]

from .reconciliation import reconciliation
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/reconciliation/",reconciliation)]

from .declarations import declarations
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/declarations/",declarations)]

from .commercial_workspace import commercial_workspace
urlpatterns += [path("commercial/",commercial_workspace)]

from .verification_sources import verification_sources
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/verification-plan/",verification_sources)]

from .source_registry import sources,revoke_source
urlpatterns += [path("api/organizations/<uuid:org_id>/verification-sources/",sources),path("api/organizations/<uuid:org_id>/verification-sources/<uuid:source_id>/revoke/",revoke_source)]

from .attestation import attestation_preview
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/evidence/<uuid:evidence_id>/attestation-preview/",attestation_preview)]

from .attestation_records import enroll_key,submit_attestation
urlpatterns += [path("api/organizations/<uuid:org_id>/verification-sources/<uuid:source_id>/key/",enroll_key),path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/evidence/<uuid:evidence_id>/attestations/",submit_attestation)]

from .corroboration import corroboration
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/evidence/<uuid:evidence_id>/corroboration/",corroboration)]

from .verification_workspace import verification_workspace
urlpatterns += [path("verification-workspace/",verification_workspace)]

from .financial_disputes import disputes
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/",disputes)]

from .dispute_requirements import dispute_requirements
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/requirements/",dispute_requirements)]

from .dispute_analysis import dispute_analysis
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/analysis/",dispute_analysis)]

from .dispute_gaps import dispute_gaps
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/gaps/",dispute_gaps)]

from .dispute_workflow import workflow
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/workflow/",workflow)]

from .dispute_workspace import dispute_workspace
urlpatterns += [path("dispute-workspace/",dispute_workspace)]

from .temporal_review import temporal
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/temporal-review/",temporal)]

from .financial_review import financial
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/financial-review/",financial)]

from .evidence_reuse import reuse
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/evidence-reuse/",reuse)]

from .source_review import sources as source_review_view
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/source-review/",source_review_view)]

from .manipulation_review import manipulation
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/manipulation-review/",manipulation)]

from .contradiction_workspace import contradiction_workspace
urlpatterns += [path("contradiction-workspace/",contradiction_workspace)]

from .dossier import dossier
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/dossier/",dossier)]

from .dossier_snapshots import snapshots,snapshot_detail
urlpatterns += [
    path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/dossier/snapshots/",snapshots),
    path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/dossier/snapshots/<uuid:snapshot_id>/",snapshot_detail),
]

from .dossier_export import export_snapshot
urlpatterns += [path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/dossier/snapshots/<uuid:snapshot_id>/export/<str:format>/",export_snapshot)]

from .dossier_workspace import dossier_workspace
urlpatterns += [path("dossier-workspace/",dossier_workspace)]

from .institutional_registry import integrations,revoke_integration
urlpatterns += [
    path("api/organizations/<uuid:org_id>/institutional-integrations/",integrations),
    path("api/organizations/<uuid:org_id>/institutional-integrations/<uuid:integration_id>/revoke/",revoke_integration),
]

from .institutional_protocol import preview as institutional_preview
urlpatterns += [path("api/organizations/<uuid:org_id>/institutional-integrations/<uuid:integration_id>/evidence/preview/",institutional_preview)]

from .institutional_exchange import register_key,receive
urlpatterns += [path("api/organizations/<uuid:org_id>/institutional-integrations/<uuid:integration_id>/key/",register_key),path("api/organizations/<uuid:org_id>/institutional-integrations/<uuid:integration_id>/evidence/receive/",receive)]

from .institutional_requests import requests as institutional_requests,link_candidate
urlpatterns += [path("api/organizations/<uuid:org_id>/institutional-integrations/<uuid:integration_id>/verification-requests/",institutional_requests),path("api/organizations/<uuid:org_id>/institutional-integrations/<uuid:integration_id>/verification-requests/<uuid:request_id>/candidate/",link_candidate)]

from .hub import hub
urlpatterns += [path("hub/",hub,name="pixshield_hub")]

from .connector_demo import demo as connector_demo, demo_api as connector_demo_api
urlpatterns += [path("connector-demo/",connector_demo),path("api/connector-demo/",connector_demo_api)]

from .acceleration import acceleration,acceleration_page
urlpatterns += [path("acceleration/",acceleration_page),path("api/organizations/<uuid:org_id>/commercial-transactions/<uuid:transaction_id>/disputes/<uuid:dispute_id>/acceleration/",acceleration)]

from .acceleration import benchmark_api
urlpatterns += [path("api/acceleration/benchmark/",benchmark_api)]
