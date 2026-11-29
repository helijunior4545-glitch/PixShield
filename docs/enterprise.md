# Enterprise foundation V2

Independent implementation inspired by the documented Tazama Rule Studio and Case Management patterns:
- https://github.com/tazama-lf/rule-studio
- https://github.com/tazama-lf/case-management-system

Implemented: stateless investigation, deterministic contextual rules, static URL checks (no outbound requests), synthetic baseline/candidate simulation, canonical report digest and JSON export. No third-party source copied.

Not implemented: persistent cases, tenant authentication/RBAC, rule approval/version storage, graph correlation, AI, transaction feeds, production security review. Current workspace is an anonymous sandbox; do not submit real personal data. Rules are heuristic and not calibrated fraud probabilities. Digest is not a signature.

Run python manage.py test and python manage.py runserver. No database migrations for this increment. Existing Pix API preserved; classic inspector at /inspector/.
