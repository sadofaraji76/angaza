"""Shared fixtures: embedded PG (real server), app client, tenant factories.

The suite runs against the real PostgreSQL 16 instance (unix socket) with a
dedicated test database (angaza_test) — migration-run + seed per session,
transaction-rollback per test where practical. Two tenants (org A/B) are
provisioned for isolation probes (TESTING.md §4 factories tenant-A/B pair).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI

os.environ.setdefault("ANGAZA_DB_HOST", str(Path(__file__).resolve().parents[1] / ".pgdata"))
os.environ.setdefault("ANGAZA_DB_USER", "angaza")
os.environ.setdefault("ANGAZA_DB_PASSWORD", "angaza-dev-only")
os.environ.setdefault("ANGAZA_DB_NAME", "angaza_test")

BACKEND = Path(__file__).resolve().parents[1]

PSQL = os.environ.get("ANGAZA_TEST_PSQL") or shutil.which("psql")
if not PSQL:
    raise RuntimeError("psql haijapatikana. Sakinisha PostgreSQL kwanza.")
PG_HOST = os.environ.get("ANGAZA_DB_HOST", str(BACKEND / ".pgdata"))
ADMIN_USER = os.environ.get("ANGAZA_TEST_PGUSER", os.environ.get("USER", "postgres"))
ADMIN_URI = os.environ.get(
    "ANGAZA_TEST_ADMIN_URI",
    f"postgresql://{ADMIN_USER}:@/postgres?host={PG_HOST}"
)
TEST_DB = "angaza_test"


def psql_admin(sql: str) -> str:
    r = subprocess.run([PSQL, ADMIN_URI, "-c", sql], capture_output=True, text=True)
    return r.stdout or r.stderr


@pytest.fixture(scope="session", autouse=True)
def provision_test_db() -> Any:
    out = psql_admin(f"SELECT 1 FROM pg_database WHERE datname='{TEST_DB}';")
    if "1 row" not in out:
        psql_admin(f"CREATE DATABASE {TEST_DB} OWNER angaza;")
    # migration + seed on the test DB
    env = os.environ.copy()
    env["ANGAZA_DB_NAME"] = TEST_DB
    env["PYTHONPATH"] = str(BACKEND / "src")
    for cmd in (["alembic", "upgrade", "head"],):
        r = subprocess.run(cmd, cwd=BACKEND, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"{' '.join(cmd)} failed:\nSTDOUT:{r.stdout}\nSTDERR:{r.stderr}")
    r = subprocess.run(
        ["python3", "-m", "angaza.scripts.seed"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"seed failed:\n{r.stdout}\n{r.stderr}")
    yield


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


from angaza.core.config import Settings  # noqa: E402
from angaza.db.engine import dispose_engine, get_sessionmaker, init_engine  # noqa: E402
from angaza.main import create_app  # noqa: E402


@pytest_asyncio.fixture()
async def app(db: Any) -> FastAPI:
    settings = Settings()
    app = create_app(settings)
    # engine is provisioned/truncated by the db fixture (dependency above)
    yield app
    await dispose_engine()


@pytest_asyncio.fixture()
async def client(app: FastAPI) -> Any:
    transport = httpx.ASGITransport(app=app)  # type: ignore[arg-type]
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c


@pytest_asyncio.fixture()
async def db() -> Any:
    """Session per test + tenant-data TRUNCATE (keeps the RBAC seed).

    The app fixture depends on this one so both share ONE engine per test
    (no re-init race, no cross-loop pooled connections).
    """
    settings = Settings()
    await dispose_engine()
    init_engine(settings)
    maker = get_sessionmaker()
    async with maker() as session:
        from sqlalchemy import text as _text

        for table in (
            "audit_logs",
            "guest_identities",
            "refresh_tokens",
            "staff_invitations",
            "hardware_assets",
            "store_settings",
            "store_users",
            "org_users",
            "users",
            "stock_reservations",
            "inventory_adjustments",
            "inventory",
            "products",
            "categories",
            "session_queue",
            "shopping_sessions",
            "stores",
            "organizations",
        ):
            await session.execute(_text(f"TRUNCATE TABLE {table} CASCADE"))
        await session.commit()
        yield session
        await session.rollback()
    await dispose_engine()


# --------------------------------------------------------------------------
# Factories (tenant-A / tenant-B pairs, TESTING.md §4)
# --------------------------------------------------------------------------


from angaza.db.models import (  # noqa: E402
    Inventory,
    Organization,
    OrgUser,
    Product,
    Role,
    Store,
    StoreSetting,
    StoreUser,
    User,
)
from angaza.modules.identity.passwords import hash_password  # noqa: E402


async def _role_id(session: Any, code: str) -> uuid.UUID:
    return (await session.execute(Role.__table__.select().where(Role.code == code))).scalar_one()


class Factory:
    """Direct-row factories for cross-tenant isolation fixtures."""

    def __init__(self, session: Any) -> None:
        self.session = session

    async def org(self, name: str) -> Organization:
        org = Organization(
            id=uuid.uuid4(),
            name=name,
            slug=f"{name.lower()}-{uuid.uuid4().hex[:8]}",
        )
        self.session.add(org)
        await self.session.flush()
        return org

    async def store(self, org: Organization, name: str, code: str) -> Store:
        store = Store(
            id=uuid.uuid4(),
            organization_id=org.id,
            name=name,
            slug=f"{name.lower()}-{uuid.uuid4().hex[:8]}",
            store_code=code,
        )
        self.session.add(store)
        await self.session.flush()
        self.session.add(StoreSetting(store_id=store.id))
        await self.session.flush()
        return store

    async def user(self, email: str, password: str | None = "correct-horse-battery") -> User:
        from sqlalchemy import select as _sel

        existing = (
            await self.session.execute(_sel(User).where(User.email == email))
        ).scalar_one_or_none()
        if existing is not None:
            return existing
        user = User(
            id=uuid.uuid4(),
            email=email,
            full_name=email.split("@")[0].title(),
            password_hash=hash_password(password) if password else None,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def store_membership(self, store: Store, user: User, role_code: str) -> StoreUser:
        role_id = await _role_id(self.session, role_code)
        row = StoreUser(id=uuid.uuid4(), store_id=store.id, user_id=user.id, role_id=role_id)
        self.session.add(row)
        await self.session.flush()
        return row

    async def org_membership(
        self, org: Organization, user: User, role_code: str = "org_manager"
    ) -> OrgUser:
        role_id = await _role_id(self.session, role_code)
        row = OrgUser(
            id=uuid.uuid4(),
            organization_id=org.id,
            user_id=user.id,
            role_id=role_id,
        )
        self.session.add(row)
        await self.session.flush()
        return row

        await self.session.commit()

    async def product(
        self, store: Store, sku: str, price_cents: int = 100
    ) -> Product:
        p = Product(
            id=uuid.uuid4(),
            store_id=store.id,
            sku=sku,
            name_sw=f"Bidhaa {sku}",
            name_en=f"Product {sku}",
            price_cents=price_cents,
        )
        self.session.add(p)
        await self.session.flush()
        return p

    async def inventory(
        self, product: Product, quantity_on_hand: int = 0
    ) -> Inventory:
        inv = Inventory(
            product_id=product.id,
            quantity_on_hand=quantity_on_hand,
            quantity_reserved=0,
        )
        self.session.add(inv)
        await self.session.flush()
        return inv

    async def commit(self) -> None:
        await self.session.commit()


@pytest_asyncio.fixture()
async def factory(db: Any) -> Factory:
    return Factory(db)
