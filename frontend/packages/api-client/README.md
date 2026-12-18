# @angaza/api-client

Typed HTTP client for the **ANGAZA REST API** (`/api/v1`).

## Scope — verified endpoints only

The TypeScript types in `src/types.ts` and the functions in `src/endpoints.ts`
are pinned to [`openapi/openapi.json`](openapi/openapi.json), which is dumped
straight from the backend application (`angaza.main:app`, ANGAZA API 0.2.0 —
M1 foundation + M2 camera registry). At the time of this dump the backend
implements:

- Health: `GET /healthz`, `GET /readyz`
- Auth: `POST /api/v1/auth/login|refresh|logout|customer-token`, `GET /api/v1/auth/me`
- Admin (staff, permission-guarded): `GET /api/v1/admin/orgs/{org_id}/stores`,
  `GET /api/v1/admin/stores/{store_id}/users`
- Camera registry + presets (M2, staff): CRUD + `POST /cameras/{id}/test`,
  `GET|POST /cameras/{id}/presets`, `PATCH|DELETE /presets/{id}`

**Customer-facing commerce endpoints (public store discovery, product
catalogue, store details, live sessions, cart, orders) do not exist in the
backend yet and are therefore absent from this client.** When the backend
grows them, re-dump the OpenAPI and extend the types here — never ahead of
the backend.

## Refreshing the OpenAPI dump

```bash
cd backend
python -c "import sys; sys.path.insert(0,'src'); import json; from angaza.main import app; \
  print(json.dumps(app.openapi(), indent=2))" > ../frontend/packages/api-client/openapi/openapi.json
```

## Usage

```ts
import { AngazaClient, healthz, login } from "@angaza/api-client";

const client = new AngazaClient({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "" });
const health = await healthz(client);
```

Errors throw `ApiError` carrying the canonical envelope fields
(`code`, `message`, `requestId`, `details`, `status`).
