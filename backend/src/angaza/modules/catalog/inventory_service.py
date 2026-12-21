"""Inventory service — reserve / release / commit / expire_sweep (Stage 2, Phase 2)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.errors import ConflictError, NotFoundError
from ...db.models import Inventory, StockReservation, StockReservationStatus

DEFAULT_TTL_MINUTES = 120


class InventoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def reserve(
        self,
        product_id: uuid.UUID,
        store_id: uuid.UUID,
        quantity: int,
        *,
        ttl_minutes: int = DEFAULT_TTL_MINUTES,
    ) -> StockReservation:
        if quantity <= 0:
            raise ConflictError("INVALID_QUANTITY", "Quantity must be positive")
        inv = await self.session.scalar(
            select(Inventory)
            .where(Inventory.product_id == product_id)
            .with_for_update()
        )
        if inv is None:
            raise NotFoundError()
        available = inv.quantity_on_hand - inv.quantity_reserved
        if available < quantity:
            raise ConflictError(
                "INSUFFICIENT_STOCK",
                f"Only {available} units available",
            )
        inv.quantity_reserved += quantity
        expires_at = datetime.now(UTC) + timedelta(minutes=ttl_minutes)
        reservation = StockReservation(
            id=uuid.uuid4(),
            product_id=product_id,
            store_id=store_id,
            quantity=quantity,
            status=StockReservationStatus.reserved.value,
            expires_at=expires_at,
        )
        self.session.add(reservation)
        await self.session.flush()
        return reservation

    async def release(self, reservation_id: uuid.UUID) -> StockReservation:
        res = await self.session.get(StockReservation, reservation_id)
        if res is None:
            raise NotFoundError()
        if res.status not in (
            StockReservationStatus.reserved.value,
            StockReservationStatus.locked.value,
        ):
            raise ConflictError(
                "INVALID_RESERVATION_STATE",
                f"Cannot release reservation in status {res.status}",
            )
        inv = await self.session.scalar(
            select(Inventory)
            .where(Inventory.product_id == res.product_id)
            .with_for_update()
        )
        if inv is not None:
            inv.quantity_reserved = max(0, inv.quantity_reserved - res.quantity)
        res.status = StockReservationStatus.released.value
        await self.session.flush()
        return res

    async def commit(self, reservation_id: uuid.UUID) -> StockReservation:
        res = await self.session.get(StockReservation, reservation_id)
        if res is None:
            raise NotFoundError()
        if res.status not in (
            StockReservationStatus.reserved.value,
            StockReservationStatus.locked.value,
        ):
            raise ConflictError(
                "INVALID_RESERVATION_STATE",
                f"Cannot commit reservation in status {res.status}",
            )
        inv = await self.session.scalar(
            select(Inventory)
            .where(Inventory.product_id == res.product_id)
            .with_for_update()
        )
        if inv is None:
            raise NotFoundError()
        inv.quantity_reserved = max(0, inv.quantity_reserved - res.quantity)
        inv.quantity_on_hand = max(0, inv.quantity_on_hand - res.quantity)
        res.status = StockReservationStatus.committed.value
        await self.session.flush()
        return res

    async def expire_sweep(self, *, now: datetime | None = None) -> int:
        """Mark expired reservations and release their reserved qty."""
        now = now or datetime.now(UTC)
        rows = (
            await self.session.scalars(
                select(StockReservation)
                .where(
                    StockReservation.status == StockReservationStatus.reserved.value,
                    StockReservation.expires_at.is_not(None),
                    StockReservation.expires_at < now,
                )
                .with_for_update()
            )
        ).all()
        count = 0
        for res in rows:
            inv = await self.session.scalar(
                select(Inventory)
                .where(Inventory.product_id == res.product_id)
                .with_for_update()
            )
            if inv is not None:
                inv.quantity_reserved = max(0, inv.quantity_reserved - res.quantity)
            res.status = StockReservationStatus.expired.value
            count += 1
        await self.session.flush()
        return count
