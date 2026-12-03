from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from .i18n import (
    fulfillment_label,
    payment_method_label,
    payment_status_label,
    risk_level_label,
    store_type_label,
    t,
    unit_options,
)


UNIT_LABELS: list[tuple[str, str]] = [
    ("piece", "Дана"),
    ("kg", "Килограмм"),
    ("portion", "Порция"),
]


def to_decimal(value: Decimal | str | int | float) -> Decimal:
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return Decimal("0")


def format_money(value: Decimal | str | int | float, currency: str = "KZT") -> str:
    amount = to_decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount == amount.to_integral_value():
        formatted = f"{int(amount):,}".replace(",", " ")
    else:
        formatted = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    symbol = "₸" if currency == "KZT" else currency
    return f"{formatted} {symbol}"


def format_quantity(value: Decimal | str | int | float) -> str:
    qty = to_decimal(value).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    normalized = format(qty.normalize(), "f")
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return normalized.replace(".", ",")


def format_decimal_api(value: Decimal | str | int | float, places: int = 3) -> str:
    quant = Decimal("1").scaleb(-places)
    dec = to_decimal(value).quantize(quant, rounding=ROUND_HALF_UP)
    text = format(dec.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def format_datetime(iso_value: str) -> str:
    try:
        parsed = datetime.fromisoformat(iso_value.replace("Z", "+00:00"))
        local_dt = parsed.astimezone()
        return local_dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return iso_value


def format_expiry_countdown(iso_value: str) -> tuple[str, str]:
    """Return (localized_countdown_text, urgency) where urgency is 'urgent' | 'soon' | 'normal'."""
    try:
        parsed = datetime.fromisoformat(iso_value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        hours = max(0.0, (parsed - now).total_seconds() / 3600.0)
    except ValueError:
        return format_datetime(iso_value), "normal"

    if hours < 1.0:
        return t("expiry_soon"), "urgent"
    if hours <= 8.0:
        return t("expiry_hours_left", hours=hours), "urgent"
    if hours <= 24.0:
        return t("expiry_hours_left", hours=hours), "soon"
    days = int(round(hours / 24.0))
    return t("expiry_days_left", days=max(1, days)), "normal"


def discount_percent(regular: Decimal | str | int | float, discount: Decimal | str | int | float) -> int:
    reg = to_decimal(regular)
    disc = to_decimal(discount)
    if reg <= 0 or disc >= reg:
        return 0
    pct = ((reg - disc) / reg * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return max(0, int(pct))


def role_label(role: str | None) -> str:
    if not role:
        return ""
    key = f"role_{role}"
    val = t(key)
    return val if val != key else role


def unit_label(unit: str) -> str:
    key = f"unit_{unit}"
    val = t(key)
    return val if val != key else unit


def order_status_label(status: str) -> str:
    key = f"order_status_{status}"
    val = t(key)
    return val if val != key else status


def batch_status_label(status: str) -> str:
    key = f"batch_status_{status}"
    val = t(key)
    return val if val != key else status


__all__ = [
    "UNIT_LABELS",
    "batch_status_label",
    "discount_percent",
    "format_datetime",
    "format_decimal_api",
    "format_expiry_countdown",
    "format_money",
    "format_quantity",
    "fulfillment_label",
    "order_status_label",
    "payment_method_label",
    "payment_status_label",
    "risk_level_label",
    "role_label",
    "store_type_label",
    "to_decimal",
    "unit_label",
    "unit_options",
]
