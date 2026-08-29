# IBM Envizi Connector -- Preparation (v0.1)

## API surface
IBM Envizi (Environmental Intelligence Suite / EIS) Emissions & Carbon
Performance API -- REST/JSON, resources: GHG emission records (scope 1/2/3
by category, e.g. stationary combustion, transportation & distribution,
freight), datasets, organizations/tenants. Confirmed via
developer.ibm.com/apis/catalog/envintelsuite--ibm-environmental-intelligence-suite
and github.com/IBM/ibm-envizi-emissions-api-nodejs-sdk /
github.com/IBM/Environmental-Intelligence tutorials (2026-08-29).

## Auth model
Two-step: the user provides a **Personal Access Token (PAT)** plus a
**Client ID** (both issued by their IBM Envizi tenant administrator).
This connector exchanges them for a short-lived **JWT bearer token**
via Envizi's auth endpoint, then sends
`Authorization: Bearer <jwt>` on every subsequent call, refreshing the
JWT transparently when it expires (same "static long-lived credential +
short-lived derived token" shape as several other connectors' OAuth
client-credentials flows this session, except here the long-lived
credential is a PAT, not an OAuth app secret).

## Why BYOK
Same reasoning as every other connector here -- the user's own GHG
emissions/carbon accounting data is already tracked inside THEIR OWN
IBM Envizi tenant. The PAT + Client ID are issued per-tenant from their
own IBM Envizi administration.

## Scope for v1
Read-heavy: list/get GHG emission records by scope and category,
datasets, organization/tenant info. Write: submit new emission activity
records (e.g. stationary combustion, transportation emissions) -- this
is Envizi's own primary documented use case (feeding it new activity
data for calculation), same reasoning as Watershed's write inclusion,
so included in v1 rather than deferred.

## Rate limits / known constraints
JWT tokens are short-lived and must be refreshed periodically -- this
connector caches the JWT + its expiry alongside the PAT/Client ID and
re-exchanges automatically when expired, never surfacing token
mechanics to the end user.
