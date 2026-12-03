from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from .database import get_db
from .dependencies import require_admin
from .models import InventoryBatch, Order, OrderItem, PriceHistory, Product, Store, User


router = APIRouter(prefix="/api/admin", tags=["admin"])


class AdminStatsResponse(BaseModel):
    total_users: int
    active_users: int
    total_buyers: int
    total_sellers: int
    total_stores: int
    active_stores: int
    stores_by_type: dict[str, int]
    active_batches: int
    total_orders: int
    orders_by_status: dict[str, int]
    total_gmv_kzt: Decimal
    total_estimated_savings_kzt: Decimal


class AdminUserItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: str
    full_name: str | None
    phone: str | None
    is_active: bool
    created_at: datetime


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminStoreItem(BaseModel):
    id: UUID
    name: str
    store_type: str
    city: str
    address: str
    phone: str | None
    working_hours: str | None
    owner_email: str
    is_active: bool
    active_batches_count: int
    created_at: datetime


class AdminStoreStatusUpdate(BaseModel):
    is_active: bool


class AdminBatchItem(BaseModel):
    batch_id: UUID
    product_name: str
    store_name: str
    store_type: str
    city: str
    regular_price: Decimal
    discount_price: Decimal
    quantity_available: Decimal
    status: str
    expires_at: datetime
    image_url: str | None = None


class AdminOrderItem(BaseModel):
    id: UUID
    buyer_email: str
    store_name: str
    status: str
    fulfillment_method: str
    payment_method: str
    payment_status: str
    total_amount: Decimal
    delivery_fee: Decimal
    created_at: datetime


@router.get("/stats", response_model=AdminStatsResponse)
def get_admin_stats(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminStatsResponse:
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    total_buyers = db.scalar(select(func.count(User.id)).where(User.role == "buyer")) or 0
    total_sellers = db.scalar(select(func.count(User.id)).where(User.role == "seller")) or 0
    total_stores = db.scalar(select(func.count(Store.id))) or 0
    active_stores = db.scalar(select(func.count(Store.id)).where(Store.is_active.is_(True))) or 0

    type_rows = db.execute(select(Store.store_type, func.count(Store.id)).group_by(Store.store_type)).all()
    stores_by_type = {str(st): int(cnt) for st, cnt in type_rows}

    active_batches = (
        db.scalar(
            select(func.count(InventoryBatch.id))
            .join(InventoryBatch.product)
            .join(InventoryBatch.store)
            .where(
                InventoryBatch.status == "active",
                InventoryBatch.quantity_available > 0,
                InventoryBatch.expires_at > func.now(),
                Product.is_active.is_(True),
                Store.is_active.is_(True),
            )
        )
        or 0
    )

    total_orders = db.scalar(select(func.count(Order.id))) or 0
    status_rows = db.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all()
    orders_by_status = {str(st): int(cnt) for st, cnt in status_rows}

    total_gmv = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0)).where(
            Order.status.notin_(("cancelled", "rejected", "expired"))
        )
    ) or Decimal("0.00")

    savings_rows = db.execute(
        select(OrderItem.quantity, InventoryBatch.regular_price, OrderItem.unit_price)
        .join(OrderItem.order)
        .join(OrderItem.batch)
        .where(Order.status.notin_(("cancelled", "rejected", "expired")))
    ).all()
    total_savings = Decimal("0.00")
    for qty, reg, unit_p in savings_rows:
        diff = reg - unit_p
        if diff > 0:
            total_savings += diff * qty

    return AdminStatsResponse(
        total_users=total_users,
        active_users=active_users,
        total_buyers=total_buyers,
        total_sellers=total_sellers,
        total_stores=total_stores,
        active_stores=active_stores,
        stores_by_type=stores_by_type,
        active_batches=active_batches,
        total_orders=total_orders,
        orders_by_status=orders_by_status,
        total_gmv_kzt=Decimal(total_gmv).quantize(Decimal("0.01")),
        total_estimated_savings_kzt=total_savings.quantize(Decimal("0.01")),
    )


@router.get("/users", response_model=list[AdminUserItem])
def list_admin_users(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    role: Literal["buyer", "seller", "admin"] | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[AdminUserItem]:
    query = select(User)
    if role:
        query = query.where(User.role == role)
    users = db.scalars(query.order_by(User.created_at.desc()).limit(limit)).all()
    return [AdminUserItem.model_validate(u) for u in users]


@router.patch("/users/{user_id}/status", response_model=AdminUserItem)
def set_user_active_status(
    user_id: UUID,
    payload: AdminUserStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserItem:
    if user_id == admin.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrators cannot deactivate their own account",
        )
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return AdminUserItem.model_validate(user)


@router.get("/stores", response_model=list[AdminStoreItem])
def list_admin_stores(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[AdminStoreItem]:
    stores = db.scalars(
        select(Store)
        .options(selectinload(Store.owner), selectinload(Store.batches))
        .order_by(Store.created_at.desc())
        .limit(limit)
    ).all()
    return [
        AdminStoreItem(
            id=s.id,
            name=s.name,
            store_type=s.store_type,
            city=s.city,
            address=s.address,
            phone=s.phone,
            working_hours=s.working_hours,
            owner_email=s.owner.email,
            is_active=s.is_active,
            active_batches_count=sum(1 for b in s.batches if b.status == "active"),
            created_at=s.created_at,
        )
        for s in stores
    ]


@router.patch("/stores/{store_id}/status", response_model=AdminStoreItem)
def set_store_active_status(
    store_id: UUID,
    payload: AdminStoreStatusUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminStoreItem:
    store = db.scalar(
        select(Store)
        .options(selectinload(Store.owner), selectinload(Store.batches))
        .where(Store.id == store_id)
    )
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    store.is_active = payload.is_active
    db.commit()
    db.refresh(store)
    return AdminStoreItem(
        id=store.id,
        name=store.name,
        store_type=store.store_type,
        city=store.city,
        address=store.address,
        phone=store.phone,
        working_hours=store.working_hours,
        owner_email=store.owner.email,
        is_active=store.is_active,
        active_batches_count=sum(1 for b in store.batches if b.status == "active"),
        created_at=store.created_at,
    )


@router.get("/batches", response_model=list[AdminBatchItem])
def list_admin_batches(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[AdminBatchItem]:
    batches = db.scalars(
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .join(InventoryBatch.store)
        .options(selectinload(InventoryBatch.product), selectinload(InventoryBatch.store))
        .where(Product.is_active.is_(True))
        .order_by(InventoryBatch.created_at.desc())
        .limit(limit)
    ).all()
    return [
        AdminBatchItem(
            batch_id=b.id,
            product_name=b.product.name,
            store_name=b.store.name,
            store_type=b.store.store_type,
            city=b.store.city,
            regular_price=b.regular_price,
            discount_price=b.discount_price,
            quantity_available=b.quantity_available,
            status=b.status,
            expires_at=b.expires_at,
            image_url=b.product.image_url,
        )
        for b in batches
    ]


@router.delete("/batches/{batch_id}")
def admin_remove_batch(
    batch_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    batch = db.scalar(
        select(InventoryBatch)
        .options(selectinload(InventoryBatch.product))
        .where(InventoryBatch.id == batch_id)
        .with_for_update(of=InventoryBatch)
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found")

    has_orders = db.scalar(select(OrderItem.id).where(OrderItem.batch_id == batch.id).limit(1)) is not None
    has_history = db.scalar(select(PriceHistory.id).where(PriceHistory.batch_id == batch.id).limit(1)) is not None
    if has_orders or has_history:
        batch.status = "paused"
        batch.product.is_active = False
        db.commit()
        return {"batch_id": str(batch_id), "removed": True, "archived": True}

    product = batch.product
    db.delete(batch)
    db.flush()
    db.delete(product)
    db.commit()
    return {"batch_id": str(batch_id), "removed": True, "archived": False}


@router.get("/orders", response_model=list[AdminOrderItem])
def list_admin_orders(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[AdminOrderItem]:
    orders = db.scalars(
        select(Order)
        .options(selectinload(Order.buyer), selectinload(Order.store))
        .order_by(Order.created_at.desc())
        .limit(limit)
    ).all()
    return [
        AdminOrderItem(
            id=o.id,
            buyer_email=o.buyer.email,
            store_name=o.store.name,
            status=o.status,
            fulfillment_method=o.fulfillment_method,
            payment_method=o.payment_method,
            payment_status=o.payment_status,
            total_amount=o.total_amount,
            delivery_fee=o.delivery_fee,
            created_at=o.created_at,
        )
        for o in orders
    ]
