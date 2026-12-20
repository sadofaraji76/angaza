"""Store code generator — D-1 immutable, String(8), unique."""
from __future__ import annotations

import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.models import Store


async def generate_store_code(session: AsyncSession, *, max_retries: int = 10) -> str:
    """Format: ANG + 5 digits = ANG00001 (8 chars). Retries on collision."""
    for _ in range(max_retries):
        code = f"ANG{secrets.randbelow(100000):05d}"
        exists = await session.scalar(select(Store.id).where(Store.store_code == code))
        if not exists:
            return code
    return f"ANG{secrets.token_hex(2).upper()}"[:8]
