from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .database import get_db
from .dependencies import require_buyer
from .marketplace import StoreSummary
from .models import InventoryBatch, Order, OrderItem, User


router = APIRouter(prefix="/api", tags=["orders"])


class BuyerOrderItemResponse(BaseModel):
    batch_id: UUID
    product_name: str
    unit: Literal["piece", "kg", "portion"]
    image_url: str | None = None
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal


class BuyerOrderResponse(BaseModel):
    id: UUID
    status: str
    created_at: datetime
    fulfillment_method: Literal["pickup", "delivery"] = "pickup"
    delivery_address: str | None = None
    delivery_phone: str | None = None
    delivery_fee: Decimal = Decimal("0.00")
    payment_method: str = "pay_on_pickup"
    payment_status: str = "unpaid"
    payment_reference: str | None = None
    total_amount: Decimal
    currency: Literal["KZT"]
    store: StoreSummary
    items: list[BuyerOrderItemResponse]


class BuyerOrderCancelResponse(BaseModel):
    id: UUID
    status: Literal["cancelled"]
    payment_status: str


def serialize_buyer_order(order: Order) -> BuyerOrderResponse:
    """Build an API response from the persisted order and its real product data."""
    return BuyerOrderResponse(
        id=order.id,
        status=order.status,
        created_at=order.created_at,
        fulfillment_method=order.fulfillment_method,
        delivery_address=order.delivery_address,
        delivery_phone=order.delivery_phone,
        delivery_fee=order.delivery_fee,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        payment_reference=order.payment_reference,
        total_amount=order.total_amount,
        currency=order.currency,
        store=StoreSummary.model_validate(order.store),
        items=[
            BuyerOrderItemResponse(
                batch_id=item.batch_id,
                product_name=item.batch.product.name,
                unit=item.batch.product.unit,
                image_url=item.batch.product.image_url,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in order.items
        ],
    )


@router.get("/orders", response_model=list[BuyerOrderResponse])
def list_buyer_orders(
    buyer: User = Depends(require_buyer),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[BuyerOrderResponse]:
    orders = db.scalars(
        select(Order)
        .options(
            selectinload(Order.store),
            selectinload(Order.items)
            .selectinload(OrderItem.batch)
            .selectinload(InventoryBatch.product),
        )
        .where(Order.buyer_user_id == buyer.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [serialize_buyer_order(order) for order in orders]


@router.patch("/orders/{order_id}/cancel", response_model=BuyerOrderCancelResponse)
def cancel_buyer_order(
    order_id: UUID,
    buyer: User = Depends(require_buyer),
    db: Session = Depends(get_db),
) -> BuyerOrderCancelResponse:
    order = db.scalar(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order_id, Order.buyer_user_id == buyer.id)
        .with_for_update(of=Order)
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status != "reserved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only reserved orders can be cancelled by the buyer",
        )

    items = list(order.items)
    batch_ids = sorted({item.batch_id for item in items}, key=str)
    batches = db.scalars(
        select(InventoryBatch)
        .where(InventoryBatch.id.in_(batch_ids))
        .order_by(InventoryBatch.id)
        .with_for_update(of=InventoryBatch)
    ).all()
    by_id = {b.id: b for b in batches}
    now = datetime.now(timezone.utc)
    for item in items:
        batch = by_id.get(item.batch_id)
        if batch is not None:
            batch.quantity_available += item.quantity
            if batch.status == "sold_out":
                batch.status = "active" if batch.expires_at > now else "expired"

    order.status = "cancelled"
    if order.payment_status == "paid_sandbox":
        order.payment_status = "refunded"
    db.commit()
    return BuyerOrderCancelResponse(id=order.id, status="cancelled", payment_status=order.payment_status)
