# V28 Developer Portal

Browser interface at `/developer/`. Owners may list, create and revoke integration keys in their own organization. Key material appears once, at issuance, and is kept only in the current page until discarded or navigation. A synthetic-message playground calls the existing external risk API with a newly issued token.

The dashboard shows recent credentials and their cumulative request counters; it is not a time-series analytics system. The reference includes a curl example. Browser smoke covers key issuance, external analysis, and revocation. Additional tests cover anonymous access, tenant filtering and the V27 organization attribution regression.

## Deploy

Run existing V27 migration `0010_integrationkey` via `python manage.py migrate --noinput`. V28 introduces no new migration. Use HTTPS, protect session cookies and avoid including generated API tokens in logs. A complete production integration platform would also need IP-level abuse protection, expiry and rotation, monitoring and differentiated scoped endpoints.
