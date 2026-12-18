#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

ROOT="$HOME/angaza-m1-review/angaza/backend"
BACKUP="$HOME/angaza-m2-integration-backup-$(date +%Y%m%d-%H%M%S)"

if [ ! -d "$ROOT" ]; then
  echo "ERROR: Backend haipatikani: $ROOT" >&2
  exit 1
fi
cd "$ROOT"

# Strict safety guard: only the isolated M2 test database is permitted.
export ANGAZA_DB_HOST=127.0.0.1
export ANGAZA_DB_PORT=55432
export ANGAZA_DB_USER=angaza
export ANGAZA_DB_NAME=angaza_m2_test
export PYTHONPATH=src

if [ ! -x .venv/bin/python ]; then
  echo "ERROR: Virtualenv haipo: $ROOT/.venv" >&2
  exit 1
fi
source .venv/bin/activate

DB_ID="$(psql -h 127.0.0.1 -p 55432 -U angaza -d angaza_m2_test -Atqc 'select current_database() || ":" || current_user' 2>/dev/null || true)"
if [ "$DB_ID" != "angaza_m2_test:angaza" ]; then
  echo "ERROR: Imeshindwa kuthibitisha database salama. Imepatikana: ${DB_ID:-NO_CONNECTION}" >&2
  echo "Jaribu: psql -h 127.0.0.1 -p 55432 -U angaza -d angaza_m2_test -Atqc 'select current_database(), current_user'" >&2
  exit 1
fi

mkdir -p "$BACKUP"
cp -a tests/unit "$BACKUP/" 2>/dev/null || true
[ ! -f src/angaza/api/routes_cameras.py ] || cp -a src/angaza/api/routes_cameras.py "$BACKUP/"
[ ! -f src/angaza/modules/cameras/service.py ] || cp -a src/angaza/modules/cameras/service.py "$BACKUP/"

mkdir -p scripts
cat > scripts/run_m2_integration.py <<'PY'
from __future__ import annotations

import asyncio
import os
import uuid
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

# Refuse to run against any database except the isolated M2 test database.
assert os.environ.get("ANGAZA_DB_HOST") == "127.0.0.1"
assert os.environ.get("ANGAZA_DB_PORT") == "55432"
assert os.environ.get("ANGAZA_DB_USER") == "angaza"
assert os.environ.get("ANGAZA_DB_NAME") == "angaza_m2_test"

from angaza.api.deps import StaffPrincipal, get_db, staff_principal
from angaza.db.models import (
    AuditLog, Organization, Role, Store, StoreUser, User,
)
from angaza.main import create_app
from angaza.modules.cameras.models import Camera, CameraPreset
from angaza.core.config import get_settings


@dataclass
class TestIdentity:
    user: User
    permissions: frozenset[str]


async def main() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    Session = async_sessionmaker(engine, expire_on_commit=False)

    # Verify actual connection target before any fixture writes.
    async with engine.connect() as conn:
        from sqlalchemy import text
        row = (await conn.execute(text("select current_database(), current_user, inet_server_port()"))).one()
        assert row[0] == "angaza_m2_test" and row[1] == "angaza" and row[2] == 55432, row

    run_id = uuid.uuid4().hex[:10]
    org_id, store_id, user_id, operator_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    admin_email = f"m2-admin-{run_id}@test.invalid"
    operator_email = f"m2-operator-{run_id}@test.invalid"
    app = create_app(settings)
    active_identity: TestIdentity | None = None

    async def override_db():
        async with Session() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    async def override_staff():
        assert active_identity is not None
        return StaffPrincipal(user=active_identity.user, permissions=active_identity.permissions)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[staff_principal] = override_staff
    transport = httpx.ASGITransport(app=app)
    client = httpx.AsyncClient(transport=transport, base_url="http://m2.test")
    results: list[tuple[str, bool, str]] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))
        print(("PASS" if ok else "FAIL") + " | " + name + (" | " + detail if detail else ""))

    try:
        async with Session() as db:
            admin_role = (await db.execute(select(Role).where(Role.code == "store_admin"))).scalar_one()
            operator_role = (await db.execute(select(Role).where(Role.code == "operator"))).scalar_one()
            org = Organization(id=org_id, name=f"M2 Integration {run_id}", slug=f"m2-integration-{run_id}")
            store = Store(id=store_id, organization_id=org_id, name="M2 Test Store", slug=f"m2-store-{run_id}", store_code=f"M{run_id[:7]}".upper())
            admin = User(id=user_id, email=admin_email, full_name="M2 Test Admin", password_hash=None)
            operator = User(id=operator_id, email=operator_email, full_name="M2 Test Operator", password_hash=None)
            db.add_all([org, store, admin, operator])
            await db.flush()
            db.add_all([
                StoreUser(id=uuid.uuid4(), store_id=store_id, user_id=user_id, role_id=admin_role.id),
                StoreUser(id=uuid.uuid4(), store_id=store_id, user_id=operator_id, role_id=operator_role.id),
            ])
            await db.commit()
            # Permissions mirror the authoritative role catalog (PERMISSIONS.md v0.2.0).
            admin_identity = TestIdentity(admin, frozenset({"cameras:manage", "presets:manage"}))
            operator_identity = TestIdentity(operator, frozenset({"cameras:control"}))

        active_identity = admin_identity
        base = "/api/v1/admin"
        store_path = f"{base}/stores/{store_id}/cameras"

        # Camera create + response secret-field exclusion.
        response = await client.post(store_path, json={"name": "Front Camera", "provider_type": "simulated", "camera_metadata": {"zone": "front"}})
        ok = response.status_code == 201
        camera_id = response.json().get("id") if ok else None
        body = response.json() if ok else {}
        ok = ok and not ({"stream_url", "provider_camera_id", "credentials", "password", "token"} & set(body))
        record("camera create + response does not expose connection secrets", ok, f"HTTP {response.status_code}")

        # List and update.
        response = await client.get(store_path)
        record("camera list", response.status_code == 200 and len(response.json().get("cameras", [])) >= 1, f"HTTP {response.status_code}")
        response = await client.patch(f"{base}/cameras/{camera_id}", json={"name": "Front Camera Updated"}) if camera_id else None
        record("camera update", bool(response and response.status_code == 200 and response.json().get("name") == "Front Camera Updated"), f"HTTP {response.status_code if response else 'SKIPPED'}")

        # Duplicate camera name should be a conflict.
        response = await client.post(store_path, json={"name": "Front Camera Updated", "provider_type": "simulated"})
        record("duplicate camera name returns 409", response.status_code == 409, f"HTTP {response.status_code}")

        # Provider health/test on simulator.
        response = await client.post(f"{base}/cameras/{camera_id}/test") if camera_id else None
        record("simulated camera test", bool(response and response.status_code == 200), f"HTTP {response.status_code if response else 'SKIPPED'}")

        # Preset CRUD.
        response = await client.post(f"{base}/cameras/{camera_id}/presets", json={"name": "Wide View", "description": "Front display", "settings": {"pan": 10, "tilt": 5, "zoom": 2}}) if camera_id else None
        preset_id = response.json().get("id") if response and response.status_code == 201 else None
        record("preset create", bool(response and response.status_code == 201), f"HTTP {response.status_code if response else 'SKIPPED'}")
        response = await client.get(f"{base}/cameras/{camera_id}/presets") if camera_id else None
        record("preset list", bool(response and response.status_code == 200 and len(response.json().get("presets", [])) == 1), f"HTTP {response.status_code if response else 'SKIPPED'}")
        response = await client.patch(f"{base}/presets/{preset_id}", json={"name": "Wide View Updated"}) if preset_id else None
        record("preset update", bool(response and response.status_code == 200 and response.json().get("name") == "Wide View Updated"), f"HTTP {response.status_code if response else 'SKIPPED'}")
        response = await client.post(f"{base}/cameras/{camera_id}/presets", json={"name": "Wide View Updated"}) if camera_id else None
        record("duplicate preset name returns 409", bool(response and response.status_code == 409), f"HTTP {response.status_code if response else 'SKIPPED'}")

        # Operator has cameras:control but must not manage camera registry.
        active_identity = operator_identity
        response = await client.get(store_path)
        record("operator cannot manage camera registry (403)", response.status_code == 403, f"HTTP {response.status_code}")

        # Tenant boundary: a store in another organization is created temporarily.
        active_identity = admin_identity
        other_org_id, other_store_id = uuid.uuid4(), uuid.uuid4()
        async with Session() as db:
            other_org = Organization(id=other_org_id, name=f"Other M2 {run_id}", slug=f"m2-other-org-{run_id}")
            other_store = Store(id=other_store_id, organization_id=other_org_id, name="Other Store", slug=f"m2-other-store-{run_id}", store_code=f"X{run_id[:7]}".upper())
            db.add_all([other_org, other_store])
            await db.commit()
        response = await client.get(f"{base}/stores/{other_store_id}/cameras")
        record("cross-tenant store access returns 404", response.status_code == 404, f"HTTP {response.status_code}")

        # Hardware provider is intentionally unconfigured and must fail closed.
        response = await client.post(store_path, json={"name": "Hardware Stub", "provider_type": "hardware"})
        hardware_id = response.json().get("id") if response.status_code == 201 else None
        response = await client.post(f"{base}/cameras/{hardware_id}/test") if hardware_id else None
        record("unconfigured hardware provider returns 503", bool(response and response.status_code == 503), f"HTTP {response.status_code if response else 'SKIPPED'}")

        # Audit trail is persisted for successful domain operations and cross-tenant denial.
        async with Session() as db:
            actions = set((await db.execute(select(AuditLog.action).where(AuditLog.store_id == store_id))).scalars().all())
            cross_tenant = (await db.execute(select(AuditLog).where(AuditLog.action == "tenant.cross_tenant_denied", AuditLog.target_id == other_store_id))).scalar_one_or_none()
        expected = {"camera.created", "camera.updated", "camera.tested", "camera_preset.created", "camera_preset.updated"}
        record("audit events persisted", expected.issubset(actions), f"found={','.join(sorted(actions))}")
        record("cross-tenant denial audited", cross_tenant is not None)

        # Delete preset and camera through API.
        if preset_id:
            response = await client.delete(f"{base}/presets/{preset_id}")
            record("preset delete", response.status_code == 204, f"HTTP {response.status_code}")
        if camera_id:
            response = await client.delete(f"{base}/cameras/{camera_id}")
            record("camera delete", response.status_code == 204, f"HTTP {response.status_code}")

        # Remove only records created by this run; never truncate shared tables.
        async with Session() as db:
            await db.execute(AuditLog.__table__.delete().where(AuditLog.request_id.like("m2-%")))
            # Explicitly remove records by our unique IDs/emails; camera rows cascade with stores.
            await db.execute(StoreUser.__table__.delete().where(StoreUser.user_id.in_([user_id, operator_id])))
            await db.execute(AuditLog.__table__.delete().where(AuditLog.store_id.in_([store_id, other_store_id])))
            await db.execute(Store.__table__.delete().where(Store.id.in_([store_id, other_store_id])))
            await db.execute(Organization.__table__.delete().where(Organization.id.in_([org_id, other_org_id])))
            await db.execute(User.__table__.delete().where(User.id.in_([user_id, operator_id])))
            await db.commit()

    finally:
        await client.aclose()
        await engine.dispose()

    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed
    print("\n========== M2 INTEGRATION SUMMARY ==========")
    print(f"Passed: {passed} | Failed: {failed} | Total: {len(results)}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
PY

printf '\n========== STATIC CHECKS ==========\n'
python -m compileall -q src/angaza scripts/run_m2_integration.py
python -m pytest --version >/dev/null 2>&1 || true
printf 'compileall: PASS\n'
git diff --check
printf 'git diff --check: PASS\n'
printf '\n========== DATABASE TARGET ==========\n'
psql -h 127.0.0.1 -p 55432 -U angaza -d angaza_m2_test -Atqc 'select current_database(), current_user, version()'
printf '\n========== EXISTING PROVIDER TESTS ==========\n'
python tests/unit/test_camera_provider_contract.py
printf '\n========== M2 API INTEGRATION TESTS ==========\n'
python scripts/run_m2_integration.py
printf '\n========== ALEMBIC REVISION ==========\n'
alembic current
printf '\nBatch completed. Backup: %s\n' "$BACKUP"
