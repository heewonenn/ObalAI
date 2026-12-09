"""Analytics series for charts and UTF-8 CSV / PDF export endpoints backed by PostgreSQL."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from decimal import Decimal
import io
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from .database import get_db
from .dependencies import get_current_user, get_optional_user
from .models import Category, InventoryBatch, Order, OrderItem, PriceHistory, Product, Store, User

router = APIRouter(tags=["analytics-and-export"])


# ==================== ANALYTICS SCHEMAS ====================


class StoreTypeMetric(BaseModel):
    store_type: str
    active_batches: int
    avg_discount_percent: float
    orders_count: int
    gmv_kzt: float


class PriceComparisonPoint(BaseModel):
    label: str
    store_type: str
    regular_price: float
    discount_price: float
    discount_percent: int


class StatusCountPoint(BaseModel):
    status: str
    count: int


class PriceHistoryPoint(BaseModel):
    product_name: str
    old_price: float
    new_price: float
    changed_at: datetime


class AnalyticsResponse(BaseModel):
    generated_at: datetime
    scope: str
    total_active_batches: int
    total_orders: int
    total_gmv_kzt: float
    total_estimated_savings_kzt: float
    by_store_type: list[StoreTypeMetric]
    price_comparison: list[PriceComparisonPoint]
    orders_by_status: list[StatusCountPoint]
    price_history: list[PriceHistoryPoint]


@router.get("/api/reports/analytics", response_model=AnalyticsResponse)
def get_analytics_report(
    scope: Literal["platform", "seller"] = Query(default="platform"),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> AnalyticsResponse:
    """Return real PostgreSQL aggregated metrics for bar/line charts (no synthetic data)."""
    now = datetime.now(timezone.utc)
    store_filter_id: UUID | None = None
    actual_scope = "platform"

    if scope == "seller" and user is not None and user.role == "seller":
        seller_store = db.scalar(select(Store).where(Store.owner_user_id == user.id))
        if seller_store is not None:
            store_filter_id = seller_store.id
            actual_scope = "seller"

    batch_stmt = (
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .join(InventoryBatch.store)
        .options(selectinload(InventoryBatch.product), selectinload(InventoryBatch.store))
        .where(
            InventoryBatch.status == "active",
            InventoryBatch.quantity_available > 0,
            InventoryBatch.expires_at > now,
            Product.is_active.is_(True),
            Store.is_active.is_(True),
        )
        .order_by(InventoryBatch.discount_price.asc())
    )
    if store_filter_id is not None:
        batch_stmt = batch_stmt.where(InventoryBatch.store_id == store_filter_id)
    batches = list(db.scalars(batch_stmt).all())

    order_stmt = (
        select(Order)
        .join(Order.store)
        .options(
            selectinload(Order.store),
            selectinload(Order.items).selectinload(OrderItem.batch),
        )
    )
    if store_filter_id is not None:
        order_stmt = order_stmt.where(Order.store_id == store_filter_id)
    orders = list(db.scalars(order_stmt).all())

    # Aggregate by store_type
    st_batches: dict[str, list[InventoryBatch]] = {}
    for b in batches:
        st_batches.setdefault(b.store.store_type, []).append(b)

    st_orders: dict[str, list[Order]] = {}
    status_counts: dict[str, int] = {}
    total_gmv = Decimal("0")
    total_savings = Decimal("0")
    for o in orders:
        st_orders.setdefault(o.store.store_type, []).append(o)
        status_counts[o.status] = status_counts.get(o.status, 0) + 1
        if o.status not in {"cancelled", "rejected", "expired"}:
            total_gmv += o.total_amount
            for it in o.items:
                if it.batch and it.batch.regular_price > it.unit_price:
                    total_savings += (it.batch.regular_price - it.unit_price) * it.quantity

    all_types = sorted(set(st_batches.keys()) | set(st_orders.keys()))
    by_store_type: list[StoreTypeMetric] = []
    for st in all_types:
        blist = st_batches.get(st, [])
        olist = [o for o in st_orders.get(st, []) if o.status not in {"cancelled", "rejected", "expired"}]
        disc_vals = [
            float((b.regular_price - b.discount_price) / b.regular_price * 100)
            for b in blist
            if b.regular_price > 0
        ]
        avg_disc = round(sum(disc_vals) / len(disc_vals), 1) if disc_vals else 0.0
        gmv = round(float(sum((o.total_amount for o in olist), Decimal("0"))), 2)
        by_store_type.append(
            StoreTypeMetric(
                store_type=st,
                active_batches=len(blist),
                avg_discount_percent=avg_disc,
                orders_count=len(olist),
                gmv_kzt=gmv,
            )
        )

    # Top price comparison points (up to 8 active batches with highest discount)
    sorted_for_chart = sorted(
        batches,
        key=lambda b: float((b.regular_price - b.discount_price) / b.regular_price) if b.regular_price > 0 else 0.0,
        reverse=True,
    )[:8]
    price_comparison = [
        PriceComparisonPoint(
            label=b.product.name[:24],
            store_type=b.store.store_type,
            regular_price=float(b.regular_price),
            discount_price=float(b.discount_price),
            discount_percent=round(float((b.regular_price - b.discount_price) / b.regular_price * 100))
            if b.regular_price > 0
            else 0,
        )
        for b in sorted_for_chart
    ]

    # Price history timeline
    ph_stmt = (
        select(PriceHistory)
        .join(PriceHistory.batch)
        .join(InventoryBatch.product)
        .options(selectinload(PriceHistory.batch).selectinload(InventoryBatch.product))
        .order_by(PriceHistory.changed_at.desc())
        .limit(20)
    )
    if store_filter_id is not None:
        ph_stmt = ph_stmt.where(InventoryBatch.store_id == store_filter_id)
    ph_rows = list(db.scalars(ph_stmt).all())
    ph_rows.reverse()
    price_history = [
        PriceHistoryPoint(
            product_name=row.batch.product.name[:26] if row.batch and row.batch.product else "Batch",
            old_price=float(row.old_discount_price),
            new_price=float(row.new_discount_price),
            changed_at=row.changed_at,
        )
        for row in ph_rows
    ]

    return AnalyticsResponse(
        generated_at=now,
        scope=actual_scope,
        total_active_batches=len(batches),
        total_orders=len(orders),
        total_gmv_kzt=round(float(total_gmv), 2),
        total_estimated_savings_kzt=round(float(total_savings), 2),
        by_store_type=by_store_type,
        price_comparison=price_comparison,
        orders_by_status=[StatusCountPoint(status=k, count=v) for k, v in sorted(status_counts.items())],
        price_history=price_history,
    )


# ==================== CSV EXPORT ENDPOINTS ====================


def _csv_response(rows: list[list[object]], headers: list[str], filename: str) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    # UTF-8 with BOM so Microsoft Excel renders Kazakh & Russian cleanly
    payload = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return Response(
        content=payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/export/orders.csv")
def export_orders_csv(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Order)
        .options(
            selectinload(Order.store),
            selectinload(Order.buyer),
            selectinload(Order.items).selectinload(OrderItem.batch).selectinload(InventoryBatch.product),
        )
        .order_by(Order.created_at.desc())
        .limit(500)
    )
    if user.role == "buyer":
        stmt = stmt.where(Order.buyer_user_id == user.id)
    elif user.role == "seller":
        store = db.scalar(select(Store).where(Store.owner_user_id == user.id))
        if store is None:
            return _csv_response([], ["order_code", "status", "total_amount"], "obalai_orders.csv")
        stmt = stmt.where(Order.store_id == store.id)

    orders = list(db.scalars(stmt).all())
    headers = [
        "order_code",
        "created_at",
        "buyer_email",
        "store_name",
        "store_type",
        "status",
        "fulfillment_method",
        "payment_method",
        "payment_status",
        "payment_reference",
        "delivery_fee_kzt",
        "total_amount_kzt",
        "items",
    ]
    rows: list[list[object]] = []
    for o in orders:
        code = f"OB-{str(o.id).replace('-', '')[:8].upper()}"
        items_str = "; ".join(
            f"{(it.batch.product.name if it.batch and it.batch.product else 'Item')} x {it.quantity:g} ({int(it.line_total)} KZT)"
            for it in o.items
        )
        rows.append(
            [
                code,
                o.created_at.isoformat(),
                o.buyer.email if o.buyer else "",
                o.store.name if o.store else "",
                o.store.store_type if o.store else "",
                o.status,
                o.fulfillment_method,
                o.payment_method,
                o.payment_status,
                o.payment_reference or "",
                f"{o.delivery_fee:.2f}",
                f"{o.total_amount:.2f}",
                items_str,
            ]
        )
    return _csv_response(rows, headers, "obalai_orders.csv")


@router.get("/api/export/batches.csv")
def export_batches_csv(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(InventoryBatch)
        .join(InventoryBatch.product)
        .join(InventoryBatch.store)
        .options(
            selectinload(InventoryBatch.product).selectinload(Product.category),
            selectinload(InventoryBatch.store),
        )
        .order_by(InventoryBatch.expires_at.asc())
        .limit(500)
    )
    if user is not None and user.role == "seller":
        store = db.scalar(select(Store).where(Store.owner_user_id == user.id))
        if store is not None:
            stmt = stmt.where(InventoryBatch.store_id == store.id)
    elif user is None or user.role != "admin":
        now = datetime.now(timezone.utc)
        stmt = stmt.where(
            InventoryBatch.status == "active",
            InventoryBatch.quantity_available > 0,
            InventoryBatch.expires_at > now,
        )

    batches = list(db.scalars(stmt).all())
    headers = [
        "batch_id",
        "product_name",
        "category",
        "store_name",
        "store_type",
        "city",
        "unit",
        "quantity_available",
        "regular_price_kzt",
        "discount_price_kzt",
        "discount_percent",
        "status",
        "expires_at",
    ]
    rows: list[list[object]] = []
    for b in batches:
        disc_pct = (
            round(float((b.regular_price - b.discount_price) / b.regular_price * 100))
            if b.regular_price > 0
            else 0
        )
        rows.append(
            [
                str(b.id),
                b.product.name,
                b.product.category.slug if b.product.category else "",
                b.store.name,
                b.store.store_type,
                b.store.city,
                b.product.unit,
                f"{b.quantity_available:g}",
                f"{b.regular_price:.2f}",
                f"{b.discount_price:.2f}",
                disc_pct,
                b.status,
                b.expires_at.isoformat(),
            ]
        )
    return _csv_response(rows, headers, "obalai_batches.csv")


# ==================== PURE-PYTHON PDF 1.4 GENERATOR ====================


_CYR_MAP = {
    "А": "A", "а": "a", "Ә": "A", "ә": "a", "Б": "B", "б": "b", "В": "V", "в": "v",
    "Г": "G", "г": "g", "Ғ": "Gh", "ғ": "gh", "Д": "D", "д": "d", "Е": "E", "е": "e",
    "Ё": "Yo", "ё": "yo", "Ж": "Zh", "ж": "zh", "З": "Z", "з": "z", "И": "I", "и": "i",
    "Й": "Y", "й": "y", "К": "K", "к": "k", "Қ": "Q", "қ": "q", "Л": "L", "л": "l",
    "М": "M", "м": "m", "Н": "N", "н": "n", "Ң": "Ng", "ң": "ng", "О": "O", "о": "o",
    "Ө": "O", "ө": "o", "П": "P", "п": "p", "Р": "R", "р": "r", "С": "S", "с": "s",
    "Т": "T", "т": "t", "У": "U", "у": "u", "Ұ": "U", "ұ": "u", "Ү": "U", "ү": "u",
    "Ф": "F", "ф": "f", "Х": "Kh", "х": "kh", "Һ": "H", "һ": "h", "Ц": "Ts", "ц": "ts",
    "Ч": "Ch", "ч": "ch", "Ш": "Sh", "ш": "sh", "Щ": "Shch", "щ": "shch", "Ъ": "", "ъ": "",
    "Ы": "Y", "ы": "y", "І": "I", "і": "i", "Ь": "", "ь": "", "Э": "E", "э": "e",
    "Ю": "Yu", "ю": "yu", "Я": "Ya", "я": "ya", "₸": "KZT", "—": "-", "–": "-", "·": "|",
}


def _pdf_safe_ascii(text: str) -> str:
    out = []
    for ch in text:
        if 32 <= ord(ch) <= 126:
            out.append(ch)
        elif ch in _CYR_MAP:
            out.append(_CYR_MAP[ch])
        else:
            out.append(" ")
    s = "".join(out)
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_simple_pdf(title: str, lines: list[str]) -> bytes:
    """Create a valid PDF 1.4 binary document with standard Helvetica font."""
    stream_cmds = [
        "0.14 0.29 0.19 rg",
        "45 770 505 42 re f",
        "1 1 1 rg",
        "BT /F2 16 Tf 58 786 Td (" + _pdf_safe_ascii(title) + ") Tj ET",
        "0.10 0.10 0.10 rg",
    ]
    y = 742
    for ln in lines[:44]:
        if ln.startswith("## "):
            stream_cmds.append(f"0.14 0.29 0.19 rg BT /F2 12 Tf 45 {y} Td ({_pdf_safe_ascii(ln[3:])}) Tj ET 0.10 0.10 0.10 rg")
            y -= 18
        elif ln == "---":
            stream_cmds.append(f"0.75 0.80 0.76 RG 45 {y + 6} m 550 {y + 6} l S")
            y -= 12
        else:
            stream_cmds.append(f"BT /F1 10.5 Tf 45 {y} Td ({_pdf_safe_ascii(ln[:92])}) Tj ET")
            y -= 15
        if y < 50:
            break

    content = ("\n".join(stream_cmds) + "\n").encode("latin-1")

    objects: list[bytes] = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        f"6 0 obj << /Length {len(content)} >> stream\n".encode("ascii") + content + b"endstream endobj\n",
    ]

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return buf.getvalue()


@router.get("/api/export/orders/{order_id}/receipt.pdf")
def export_order_receipt_pdf(
    order_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.scalar(
        select(Order)
        .options(
            selectinload(Order.store),
            selectinload(Order.buyer),
            selectinload(Order.items).selectinload(OrderItem.batch).selectinload(InventoryBatch.product),
        )
        .where(Order.id == order_id)
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    if user.role != "admin" and order.buyer_user_id != user.id and order.store.owner_user_id != user.id:
        raise HTTPException(status_code=403, detail="Not permitted to export this order")

    code = f"OB-{str(order.id).replace('-', '')[:8].upper()}"
    lines = [
        f"## Order Receipt: {code}",
        f"Date: {order.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
        f"Buyer: {order.buyer.full_name or order.buyer.email} ({order.buyer.email})",
        f"Store: {order.store.name} [{order.store.store_type}]",
        f"Address: {order.store.city}, {order.store.address}",
        f"Status: {order.status.upper()} | Fulfillment: {order.fulfillment_method}",
        f"Payment: {order.payment_method} ({order.payment_status})"
        + (f" | Ref: {order.payment_reference}" if order.payment_reference else ""),
        "---",
        "## Items:",
    ]
    for idx, it in enumerate(order.items, start=1):
        pname = it.batch.product.name if it.batch and it.batch.product else "Product"
        lines.append(f"{idx}. {pname}  x {it.quantity:g}  @ {int(it.unit_price)} KZT  = {int(it.line_total)} KZT")
    lines.extend(
        [
            "---",
            f"Delivery fee: {int(order.delivery_fee)} {order.currency}",
            f"## TOTAL: {int(order.total_amount)} {order.currency}",
            "",
            "Generated by ObalAi Smart Food-Saving Platform (PostgreSQL).",
        ]
    )
    pdf_bytes = _build_simple_pdf(f"ObalAi Official Receipt - {code}", lines)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="obalai_receipt_{code}.pdf"'},
    )


@router.get("/api/export/summary.pdf")
def export_summary_pdf(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analytics = get_analytics_report(
        scope="seller" if user.role == "seller" else "platform",
        user=user,
        db=db,
    )
    lines = [
        f"## ObalAi Analytics Summary ({analytics.scope.upper()})",
        f"Generated: {analytics.generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
        f"Requested by: {user.email} (role: {user.role})",
        "---",
        f"Active catalog batches: {analytics.total_active_batches}",
        f"Total orders recorded:  {analytics.total_orders}",
        f"Gross Merchandise Value (GMV): {int(analytics.total_gmv_kzt)} KZT",
        f"Estimated Buyer Savings:       {int(analytics.total_estimated_savings_kzt)} KZT",
        "---",
        "## Breakdown by Store Type:",
    ]
    for st in analytics.by_store_type:
        lines.append(
            f"- {st.store_type:12s} | batches: {st.active_batches:2d} | avg discount: {st.avg_discount_percent:4.1f}% "
            f"| orders: {st.orders_count:2d} | GMV: {int(st.gmv_kzt)} KZT"
        )
    lines.append("---")
    lines.append("## Top Active Deals:")
    for pc in analytics.price_comparison[:8]:
        lines.append(
            f"- {pc.label:26s} | {int(pc.regular_price)} -> {int(pc.discount_price)} KZT (-{pc.discount_percent}%)"
        )
    pdf_bytes = _build_simple_pdf("ObalAi Platform Analytics Report", lines)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="obalai_summary_report.pdf"'},
    )
