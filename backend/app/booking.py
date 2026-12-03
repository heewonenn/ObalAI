from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .database import get_db
from .dependencies import require_buyer
from .marketplace import StoreSummary
from .models import ActivityEvent, InventoryBatch, Order, OrderItem, Product, Store, User


router = APIRouter(prefix="/api", tags=["orders"])

RESERVATION_TTL = timedelta(hours=2)
MONEY_QUANT = Decimal("0.01")
DELIVERY_BASE_FEE = Decimal("500.00")
FREE_DELIVERY_THRESHOLD = Decimal("3000.00")

PaymentMethod = Literal["pay_on_pickup", "pay_at_pickup", "card_sandbox", "kaspi_qr_sandbox"]


def _luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    reverse = digits[::-1]
    for i, ch in enumerate(reverse):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _compute_delivery_fee(fulfillment_method: str, items_subtotal: Decimal) -> Decimal:
    if fulfillment_method != "delivery":
        return Decimal("0.00")
    if items_subtotal >= FREE_DELIVERY_THRESHOLD:
        return Decimal("0.00")
    return DELIVERY_BASE_FEE


class SandboxCardInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    card_number: str = Field(min_length=13, max_length=25)
    card_expiry: str = Field(min_length=4, max_length=7)
    card_cvc: str = Field(min_length=3, max_length=4)

    @model_validator(mode="after")
    def validate_card(self) -> "SandboxCardInput":
        digits = "".join(ch for ch in self.card_number if ch.isdigit())
        if not _luhn_valid(digits):
            raise ValueError("Invalid card number (failed Luhn check)")
        exp_parts = self.card_expiry.replace(" ", "").split("/")
        if len(exp_parts) != 2 or not exp_parts[0].isdigit() or not exp_parts[1].isdigit():
            raise ValueError("card_expiry must be in MM/YY format")
        month = int(exp_parts[0])
        if not (1 <= month <= 12):
            raise ValueError("card_expiry month must be between 01 and 12")
        if not self.card_cvc.isdigit() or len(self.card_cvc) not in (3, 4):
            raise ValueError("card_cvc must be 3 or 4 digits")
        return self


class ReservationItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_id: UUID
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    batch_id: UUID | None = None
    quantity: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    fulfillment_method: Literal["pickup", "delivery"] = "pickup"
    delivery_address: str | None = Field(default=None, max_length=500)
    delivery_phone: str | None = Field(default=None, max_length=32)
    payment_method: PaymentMethod = "pay_on_pickup"
    sandbox_card: SandboxCardInput | None = None
    items: list[ReservationItemCreate] | None = Field(default=None, min_length=1, max_length=20)

    @model_validator(mode="after")
    def validate_fields(self) -> "ReservationCreate":
        if self.items is None:
            if self.batch_id is None or self.quantity is None:
                raise ValueError("Provide either items or both batch_id and quantity")
            self.items = [ReservationItemCreate(batch_id=self.batch_id, quantity=self.quantity)]
        elif self.batch_id is not None or self.quantity is not None:
            raise ValueError("Provide either items or batch_id/quantity, not both")

        if self.fulfillment_method == "delivery":
            if not self.delivery_address or not self.delivery_address.strip():
                raise ValueError("delivery_address is required when fulfillment_method is delivery")
            self.delivery_address = self.delivery_address.strip()
        else:
            self.delivery_address = None
        if self.payment_method == "pay_at_pickup":
            self.payment_method = "pay_on_pickup"
        if self.payment_method == "card_sandbox" and self.sandbox_card is None:
            raise ValueError("sandbox_card details are required when payment_method is card_sandbox")
        return self


class ReservationItemResponse(BaseModel):
    batch_id: UUID
    product_id: UUID
    product_name: str
    unit: Literal["piece", "kg", "portion"]
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal


class ReservationResponse(BaseModel):
    id: UUID
    pickup_code: str
    store_id: UUID
    store: StoreSummary | None = None
    store_name: str | None = None
    store_address: str | None = None
    store_city: str | None = None
    status: str
    fulfillment_method: Literal["pickup", "delivery"]
    delivery_address: str | None
    delivery_phone: str | None = None
    delivery_fee: Decimal = Decimal("0.00")
    total_amount: Decimal
    original_total: Decimal = Decimal("0.00")
    savings_amount: Decimal = Decimal("0.00")
    currency: Literal["KZT"]
    payment_method: str = "pay_on_pickup"
    payment_status: str = "unpaid"
    payment_reference: str | None = None
    paid_at: datetime | None = None
    reservation_expires_at: datetime | None
    created_at: datetime
    items: list[ReservationItemResponse]


class StoreCheckoutError(BaseModel):
    store_id: UUID | None = None
    store_name: str | None = None
    detail: str


class MultiStoreCheckoutResponse(BaseModel):
    orders: list[ReservationResponse]
    errors: list[StoreCheckoutError]
    grand_total: Decimal
    total_delivery_fee: Decimal
    currency: Literal["KZT"] = "KZT"
    payment_mode: Literal["on_pickup", "sandbox"]


def _serialize_order(order: Order) -> ReservationResponse:
    store = order.store
    original_total = Decimal("0.00")
    items_total = Decimal("0.00")
    for item in order.items:
        original_total += (item.batch.regular_price * item.quantity).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
        items_total += item.line_total
    savings_amount = max(Decimal("0.00"), original_total - items_total).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    return ReservationResponse(
        id=order.id,
        pickup_code=f"OB-{order.id.hex[:8].upper()}",
        store_id=order.store_id,
        store=StoreSummary.model_validate(store) if store else None,
        store_name=store.name if store else None,
        store_address=store.address if store else None,
        store_city=store.city if store else None,
        status=order.status,
        fulfillment_method=order.fulfillment_method,
        delivery_address=order.delivery_address,
        delivery_phone=order.delivery_phone,
        delivery_fee=order.delivery_fee,
        total_amount=order.total_amount,
        original_total=original_total,
        savings_amount=savings_amount,
        currency=order.currency,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        payment_reference=order.payment_reference,
        paid_at=order.paid_at,
        reservation_expires_at=order.reservation_expires_at,
        created_at=order.created_at,
        items=[
            ReservationItemResponse(
                batch_id=item.batch_id,
                product_id=item.batch.product_id,
                product_name=item.batch.product.name,
                unit=item.batch.product.unit,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in order.items
        ],
    )


def _load_order(db: Session, order_id: UUID) -> Order:
    return db.scalar(
        select(Order)
        .options(
            selectinload(Order.store),
            selectinload(Order.items).selectinload(OrderItem.batch).selectinload(InventoryBatch.product),
        )
        .where(Order.id == order_id)
    )


def _load_idempotent_order(db: Session, buyer_id: UUID, idempotency_key: UUID) -> Order | None:
    return db.scalar(
        select(Order)
        .options(
            selectinload(Order.store),
            selectinload(Order.items).selectinload(OrderItem.batch).selectinload(InventoryBatch.product),
        )
        .where(Order.buyer_user_id == buyer_id, Order.idempotency_key == idempotency_key)
    )


def _resolve_payment(payment_method: PaymentMethod, now: datetime) -> tuple[str, str | None, datetime | None]:
    if payment_method in ("card_sandbox", "kaspi_qr_sandbox"):
        prefix = "CARD" if payment_method == "card_sandbox" else "KQR"
        return "paid_sandbox", f"PAY-{prefix}-{uuid4().hex[:8].upper()}", now
    return "unpaid", None, None


def _create_single_store_order(
    db: Session,
    buyer: User,
    store_batches: list[InventoryBatch],
    requested: dict[UUID, Decimal],
    fulfillment_method: Literal["pickup", "delivery"],
    delivery_address: str | None,
    delivery_phone: str | None,
    payment_method: PaymentMethod,
    idempotency_key: UUID | None,
    now: datetime,
) -> Order:
    store_id = store_batches[0].store_id
    items_subtotal = Decimal("0.00")
    order_items: list[OrderItem] = []

    for batch in store_batches:
        qty = requested[batch.id]
        if (
            batch.status != "active"
            or batch.expires_at <= now
            or not batch.product.is_active
            or not batch.store.is_active
        ):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Batch is no longer available")
        if batch.quantity_available < qty:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Insufficient batch quantity available")

        line_total = (batch.discount_price * qty).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
        batch.quantity_available -= qty
        if batch.quantity_available == 0:
            batch.status = "sold_out"
        items_subtotal += line_total
        order_items.append(
            OrderItem(
                batch_id=batch.id,
                quantity=qty,
                unit_price=batch.discount_price,
                line_total=line_total,
            )
        )

    delivery_fee = _compute_delivery_fee(fulfillment_method, items_subtotal)
    total_amount = (items_subtotal + delivery_fee).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    payment_status, payment_ref, paid_at = _resolve_payment(payment_method, now)
    earliest_expiry = min(batch.expires_at for batch in store_batches)

    order = Order(
        buyer_user_id=buyer.id,
        idempotency_key=idempotency_key,
        store_id=store_id,
        status="reserved",
        fulfillment_method=fulfillment_method,
        delivery_address=delivery_address,
        delivery_phone=delivery_phone or buyer.phone,
        delivery_fee=delivery_fee,
        total_amount=total_amount,
        currency="KZT",
        payment_method=payment_method,
        payment_status=payment_status,
        payment_reference=payment_ref,
        paid_at=paid_at,
        reservation_expires_at=min(now + RESERVATION_TTL, earliest_expiry),
        items=order_items,
    )
    db.add(order)
    db.flush()

    for batch in store_batches:
        db.add(
            ActivityEvent(
                user_id=buyer.id,
                event_type="booking_created",
                batch_id=batch.id,
            )
        )
    return order


@router.post(
    "/orders",
    response_model=ReservationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"model": ReservationResponse, "description": "Existing reservation"}},
)
def reserve_batches(
    payload: ReservationCreate,
    response: Response,
    idempotency_key: UUID = Header(..., alias="Idempotency-Key"),
    buyer: User = Depends(require_buyer),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    existing = _load_idempotent_order(db, buyer.id, idempotency_key)
    if existing is not None:
        response.status_code = status.HTTP_200_OK
        return _serialize_order(existing)

    requested: dict[UUID, Decimal] = {}
    for item in payload.items:
        requested[item.batch_id] = requested.get(item.batch_id, Decimal("0")) + item.quantity

    batch_ids = sorted(requested, key=str)
    batches = db.scalars(
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .join(InventoryBatch.store)
        .options(selectinload(InventoryBatch.product), selectinload(InventoryBatch.store))
        .where(InventoryBatch.id.in_(batch_ids))
        .order_by(InventoryBatch.id)
        .with_for_update(of=InventoryBatch)
    ).all()

    if len(batches) != len(batch_ids):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more batches were not found")

    store_ids = {batch.store_id for batch in batches}
    if len(store_ids) != 1:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="All cart items must belong to the same store (use /api/orders/checkout for multi-store carts)",
        )

    now = datetime.now(timezone.utc)
    order = _create_single_store_order(
        db=db,
        buyer=buyer,
        store_batches=batches,
        requested=requested,
        fulfillment_method=payload.fulfillment_method,
        delivery_address=payload.delivery_address,
        delivery_phone=payload.delivery_phone,
        payment_method=payload.payment_method,
        idempotency_key=idempotency_key,
        now=now,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "uq_orders_buyer_idempotency_key":
            existing = _load_idempotent_order(db, buyer.id, idempotency_key)
            if existing is not None:
                response.status_code = status.HTTP_200_OK
                return _serialize_order(existing)
        raise

    return _serialize_order(_load_order(db, order.id))


@router.post(
    "/orders/checkout",
    response_model=MultiStoreCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
)
def multi_store_checkout(
    payload: ReservationCreate,
    buyer: User = Depends(require_buyer),
    db: Session = Depends(get_db),
) -> MultiStoreCheckoutResponse:
    """Split a multi-store cart by seller and atomically create one order per store."""
    requested: dict[UUID, Decimal] = {}
    for item in payload.items:
        requested[item.batch_id] = requested.get(item.batch_id, Decimal("0")) + item.quantity

    batch_ids = sorted(requested, key=str)
    all_batches = db.scalars(
        select(InventoryBatch)
        .options(selectinload(InventoryBatch.product), selectinload(InventoryBatch.store))
        .where(InventoryBatch.id.in_(batch_ids))
    ).all()

    by_id = {b.id: b for b in all_batches}
    grouped: dict[UUID, list[UUID]] = defaultdict(list)
    store_names: dict[UUID, str] = {}
    errors: list[StoreCheckoutError] = []

    for bid in batch_ids:
        b = by_id.get(bid)
        if b is None:
            errors.append(StoreCheckoutError(detail=f"Batch {bid} not found"))
            continue
        grouped[b.store_id].append(bid)
        store_names[b.store_id] = b.store.name

    created_orders: list[ReservationResponse] = []
    now = datetime.now(timezone.utc)

    for store_id in sorted(grouped, key=str):
        store_batch_ids = sorted(grouped[store_id], key=str)
        try:
            locked_batches = db.scalars(
                select(InventoryBatch)
                .join(InventoryBatch.product)
                .join(InventoryBatch.store)
                .options(selectinload(InventoryBatch.product), selectinload(InventoryBatch.store))
                .where(InventoryBatch.id.in_(store_batch_ids))
                .order_by(InventoryBatch.id)
                .with_for_update(of=InventoryBatch)
            ).all()
            order = _create_single_store_order(
                db=db,
                buyer=buyer,
                store_batches=locked_batches,
                requested=requested,
                fulfillment_method=payload.fulfillment_method,
                delivery_address=payload.delivery_address,
                delivery_phone=payload.delivery_phone,
                payment_method=payload.payment_method,
                idempotency_key=uuid4(),
                now=now,
            )
            db.commit()
            created_orders.append(_serialize_order(_load_order(db, order.id)))
        except HTTPException as exc:
            db.rollback()
            errors.append(
                StoreCheckoutError(
                    store_id=store_id,
                    store_name=store_names.get(store_id),
                    detail=str(exc.detail),
                )
            )

    if not created_orders and errors:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="; ".join(e.detail for e in errors),
        )

    grand_total = sum((o.total_amount for o in created_orders), Decimal("0.00"))
    total_delivery_fee = sum((o.delivery_fee for o in created_orders), Decimal("0.00"))
    payment_mode: Literal["on_pickup", "sandbox"] = (
        "sandbox" if payload.payment_method in ("card_sandbox", "kaspi_qr_sandbox") else "on_pickup"
    )
    return MultiStoreCheckoutResponse(
        orders=created_orders,
        errors=errors,
        grand_total=grand_total,
        total_delivery_fee=total_delivery_fee,
        payment_mode=payment_mode,
    )
