"""SMTP / Local Outbox email delivery, order receipts, email logs, and password reset OTP."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import os
from pathlib import Path
import secrets
import smtplib
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .database import get_db
from .dependencies import get_current_user
from .models import EmailLog, InventoryBatch, Order, OrderItem, PasswordResetCode, User
from .security import hash_password, verify_password
from .uploads import STATIC_ROOT

OUTBOX_DIR = STATIC_ROOT / "outbox"
RESET_TTL_MINUTES = 15

router = APIRouter(tags=["email-and-password-reset"])


# ==================== SMTP / LOCAL OUTBOX TRANSPORT ====================


def _smtp_config() -> dict[str, str | int | bool]:
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587") or "587")
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    sender = os.getenv("SMTP_FROM", user or "noreply@obalai.kz").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() not in {"0", "false", "no"}
    use_ssl = os.getenv("SMTP_USE_SSL", "false").strip().lower() in {"1", "true", "yes"}
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "sender": sender,
        "use_tls": use_tls,
        "use_ssl": use_ssl,
    }


def dispatch_email(
    db: Session,
    *,
    user_id: UUID | None,
    recipient_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
    email_type: Literal["order_receipt", "password_reset", "analytics_report", "custom"] = "custom",
) -> EmailLog:
    """Send email via configured SMTP server or write RFC-822 .eml into local outbox, and log in PostgreSQL."""
    cfg = _smtp_config()
    msg = EmailMessage()
    msg["From"] = str(cfg["sender"])
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.set_content(text_body, subtype="plain", charset="utf-8")
    if html_body:
        msg.add_alternative(html_body, subtype="html", charset="utf-8")

    delivery_mode: Literal["smtp", "local_outbox"] = "smtp" if cfg["host"] else "local_outbox"
    delivery_status: Literal["sent", "failed"] = "sent"
    outbox_rel: str | None = None
    error_message: str | None = None

    if cfg["host"]:
        try:
            if cfg["use_ssl"]:
                with smtplib.SMTP_SSL(str(cfg["host"]), int(cfg["port"]), timeout=12) as srv:
                    if cfg["user"] and cfg["password"]:
                        srv.login(str(cfg["user"]), str(cfg["password"]))
                    srv.send_message(msg)
            else:
                with smtplib.SMTP(str(cfg["host"]), int(cfg["port"]), timeout=12) as srv:
                    if cfg["use_tls"]:
                        srv.starttls()
                    if cfg["user"] and cfg["password"]:
                        srv.login(str(cfg["user"]), str(cfg["password"]))
                    srv.send_message(msg)
        except Exception as exc:
            delivery_status = "failed"
            error_message = str(exc)[:400]
    else:
        OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        fname = f"{stamp}_{email_type}_{uuid4().hex[:8]}.eml"
        out_path = OUTBOX_DIR / fname
        out_path.write_bytes(msg.as_bytes())
        outbox_rel = f"/static/outbox/{fname}"

    log_entry = EmailLog(
        user_id=user_id,
        recipient_email=recipient_email,
        subject=subject[:240],
        body_preview=text_body[:1200],
        email_type=email_type,
        delivery_mode=delivery_mode,
        status=delivery_status,
        outbox_file=outbox_rel,
        error_message=error_message,
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry


# ==================== SCHEMAS ====================


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    lang: Literal["kk", "ru", "en"] = "kk"


class ForgotPasswordResponse(BaseModel):
    sent: bool
    delivery_mode: str
    expires_in_minutes: int = RESET_TTL_MINUTES
    outbox_file: str | None = None
    # Exposed ONLY in local_outbox development mode; always None when real SMTP is active.
    dev_code: str | None = None
    message: str


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_password: str = Field(min_length=8, max_length=128)


class ResetPasswordResponse(BaseModel):
    reset: bool = True


class SendOrderReceiptRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    recipient_email: EmailStr | None = None
    lang: Literal["kk", "ru", "en"] = "kk"


class SendCustomEmailRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    recipient_email: EmailStr
    subject: str = Field(min_length=2, max_length=200)
    message: str = Field(min_length=2, max_length=4000)
    email_type: Literal["analytics_report", "custom"] = "custom"


class EmailLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recipient_email: str
    subject: str
    body_preview: str
    email_type: str
    delivery_mode: str
    status: str
    outbox_file: str | None = None
    error_message: str | None = None
    created_at: datetime


# ==================== PASSWORD RESET ENDPOINTS ====================


@router.post("/api/auth/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(status_code=404, detail="No account found with this email")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is deactivated")

    code = f"{secrets.randbelow(900000) + 100000:06d}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=RESET_TTL_MINUTES)

    reset_row = PasswordResetCode(
        user_id=user.id,
        code_hash=hash_password(code),
        expires_at=expires_at,
    )
    db.add(reset_row)
    db.commit()

    subjects = {
        "kk": "ObalAi — Құпиясөзді қалпына келтіру коды",
        "ru": "ObalAi — Код восстановления пароля",
        "en": "ObalAi — Password Reset Verification Code",
    }
    bodies = {
        "kk": (
            f"Сәлеметсіз бе, {user.full_name or user.email}!\n\n"
            f"ObalAi аккаунтыңыздың құпиясөзін қалпына келтіру коды: {code}\n"
            f"Код {RESET_TTL_MINUTES} минут ішінде жарамды.\n"
            "Егер бұл сұрауды сіз жібермесеңіз, осы хатты елемеңіз."
        ),
        "ru": (
            f"Здравствуйте, {user.full_name or user.email}!\n\n"
            f"Ваш код для сброса пароля в ObalAi: {code}\n"
            f"Код действителен в течение {RESET_TTL_MINUTES} минут.\n"
            "Если вы не запрашивали сброс пароля, проигнорируйте это письмо."
        ),
        "en": (
            f"Hello {user.full_name or user.email},\n\n"
            f"Your ObalAi password reset code is: {code}\n"
            f"This code expires in {RESET_TTL_MINUTES} minutes.\n"
            "If you did not request this, please ignore this email."
        ),
    }
    html = (
        f"<div style='font-family:Arial,sans-serif;padding:20px;background:#f7f5ee;color:#1b2a1f;'>"
        f"<h2 style='color:#244a31;margin-top:0;'>ObalAi</h2>"
        f"<p>{bodies[payload.lang].replace(chr(10), '<br/>')}</p>"
        f"<div style='font-size:28px;font-weight:bold;letter-spacing:6px;padding:12px 18px;"
        f"background:#244a31;color:#ffffff;display:inline-block;border-radius:8px;'>{code}</div>"
        f"</div>"
    )

    log = dispatch_email(
        db,
        user_id=user.id,
        recipient_email=user.email,
        subject=subjects[payload.lang],
        text_body=bodies[payload.lang],
        html_body=html,
        email_type="password_reset",
    )
    if log.status == "failed":
        raise HTTPException(status_code=502, detail=f"Email delivery failed: {log.error_message}")

    msgs = {
        "kk": f"6 таңбалы қалпына келтіру коды {user.email} поштасына жіберілді ({log.delivery_mode}).",
        "ru": f"6-значный код восстановления отправлен на {user.email} ({log.delivery_mode}).",
        "en": f"A 6-digit recovery code was sent to {user.email} ({log.delivery_mode}).",
    }
    return ForgotPasswordResponse(
        sent=True,
        delivery_mode=log.delivery_mode,
        expires_in_minutes=RESET_TTL_MINUTES,
        outbox_file=log.outbox_file,
        dev_code=code if log.delivery_mode == "local_outbox" else None,
        message=msgs[payload.lang],
    )


@router.post("/api/auth/reset-password", response_model=ResetPasswordResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(status_code=400, detail="Invalid email or verification code")

    now = datetime.now(timezone.utc)
    recent_codes = list(
        db.scalars(
            select(PasswordResetCode)
            .where(
                PasswordResetCode.user_id == user.id,
                PasswordResetCode.used_at.is_(None),
                PasswordResetCode.expires_at > now,
            )
            .order_by(PasswordResetCode.created_at.desc())
            .limit(5)
        ).all()
    )
    matched: PasswordResetCode | None = None
    for row in recent_codes:
        if verify_password(payload.code, row.code_hash):
            matched = row
            break

    if matched is None:
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired")

    user.password_hash = hash_password(payload.new_password)
    matched.used_at = now
    db.commit()
    return ResetPasswordResponse(reset=True)


# ==================== EMAIL RECEIPTS & LOGS ENDPOINTS ====================


@router.post("/api/email/send-order-receipt/{order_id}", response_model=EmailLogResponse)
def send_order_receipt_email(
    order_id: UUID,
    payload: SendOrderReceiptRequest = SendOrderReceiptRequest(),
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
        raise HTTPException(status_code=403, detail="Not permitted to email this order receipt")

    recipient = str(payload.recipient_email or order.buyer.email).strip().lower()
    order_code = f"OB-{str(order.id).replace('-', '')[:8].upper()}"
    item_lines = []
    for it in order.items:
        pname = it.batch.product.name if it.batch and it.batch.product else "Өнім"
        item_lines.append(f"- {pname} x {it.quantity:g} = {int(it.line_total)} {order.currency}")

    subjects = {
        "kk": f"ObalAi — Тапсырыс чегі {order_code}",
        "ru": f"ObalAi — Чек заказа {order_code}",
        "en": f"ObalAi — Order Receipt {order_code}",
    }
    text_body = (
        f"ObalAi — Тапсырыс чегі / Order Receipt\n"
        f"Код: {order_code}\n"
        f"Мекеме / Store: {order.store.name} ({order.store.city}, {order.store.address})\n"
        f"Мәртебе / Status: {order.status} | Төлем / Payment: {order.payment_method} ({order.payment_status})\n"
        f"Алу тәсілі / Fulfillment: {order.fulfillment_method}\n"
        + (f"Жеткізу мекенжайы: {order.delivery_address}\n" if order.delivery_address else "")
        + (f"Чек №: {order.payment_reference}\n" if order.payment_reference else "")
        + "\nҚұрамы / Items:\n"
        + "\n".join(item_lines)
        + f"\n\nЖеткізу ақысы / Delivery fee: {int(order.delivery_fee)} {order.currency}"
        + f"\nБарлығы / Total: {int(order.total_amount)} {order.currency}\n"
    )
    html_items = "".join(f"<li>{ln[2:]}</li>" for ln in item_lines)
    html_body = (
        f"<div style='font-family:Arial,sans-serif;padding:20px;background:#f7f5ee;color:#1b2a1f;'>"
        f"<h2 style='color:#244a31;margin:0 0 8px;'>ObalAi · {order_code}</h2>"
        f"<p><strong>{order.store.name}</strong> — {order.store.city}, {order.store.address}</p>"
        f"<ul>{html_items}</ul>"
        f"<p><strong>Барлығы: {int(order.total_amount)} {order.currency}</strong> "
        f"({order.payment_method} · {order.payment_status})</p>"
        f"</div>"
    )

    log = dispatch_email(
        db,
        user_id=user.id,
        recipient_email=recipient,
        subject=subjects[payload.lang],
        text_body=text_body,
        html_body=html_body,
        email_type="order_receipt",
    )
    if log.status == "failed":
        raise HTTPException(status_code=502, detail=f"Email delivery failed: {log.error_message}")
    return log


@router.post("/api/email/send", response_model=EmailLogResponse, status_code=status.HTTP_201_CREATED)
def send_custom_email(
    payload: SendCustomEmailRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    html_body = (
        f"<div style='font-family:Arial,sans-serif;padding:20px;background:#f7f5ee;color:#1b2a1f;'>"
        f"<h2 style='color:#244a31;margin-top:0;'>ObalAi</h2>"
        f"<h3>{payload.subject}</h3>"
        f"<p>{payload.message.replace(chr(10), '<br/>')}</p>"
        f"<hr/><small>Жіберуші / Sent by: {user.email}</small>"
        f"</div>"
    )
    log = dispatch_email(
        db,
        user_id=user.id,
        recipient_email=str(payload.recipient_email).strip().lower(),
        subject=payload.subject,
        text_body=payload.message,
        html_body=html_body,
        email_type=payload.email_type,
    )
    if log.status == "failed":
        raise HTTPException(status_code=502, detail=f"Email delivery failed: {log.error_message}")
    return log


@router.get("/api/email/logs", response_model=list[EmailLogResponse])
def list_email_logs(
    limit: int = Query(default=30, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(EmailLog).order_by(EmailLog.created_at.desc()).limit(limit)
    if user.role != "admin":
        stmt = stmt.where((EmailLog.user_id == user.id) | (EmailLog.recipient_email == user.email))
    return list(db.scalars(stmt).all())
