"""Integration tests on PostgreSQL for password recovery, SMTP/outbox email, analytics charts, and CSV/PDF exports."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, select

from app.database import SessionLocal
from app.email_service import OUTBOX_DIR
from app.main import app
from app.models import (
    ActivityEvent,
    EmailLog,
    Favorite,
    InventoryBatch,
    Order,
    OrderItem,
    PasswordResetCode,
    PriceHistory,
    Product,
    Store,
    User,
)


def _cleanup_completion_rows() -> None:
    with SessionLocal() as db:
        u_ids = list(db.scalars(select(User.id).where(User.email.startswith("comp_"))).all())
        if not u_ids:
            return
        s_ids = list(db.scalars(select(Store.id).where(Store.owner_user_id.in_(u_ids))).all())
        b_ids = list(db.scalars(select(InventoryBatch.id).where(InventoryBatch.store_id.in_(s_ids))).all()) if s_ids else []
        p_ids = list(db.scalars(select(InventoryBatch.product_id).where(InventoryBatch.id.in_(b_ids))).all()) if b_ids else []
        o_cond = Order.buyer_user_id.in_(u_ids)
        if s_ids:
            o_cond = o_cond | Order.store_id.in_(s_ids)
        o_ids = list(db.scalars(select(Order.id).where(o_cond)).all())
        if o_ids:
            db.execute(delete(OrderItem).where(OrderItem.order_id.in_(o_ids)))
            db.execute(delete(Order).where(Order.id.in_(o_ids)))
        if b_ids:
            db.execute(delete(OrderItem).where(OrderItem.batch_id.in_(b_ids)))
            db.execute(delete(PriceHistory).where(PriceHistory.batch_id.in_(b_ids)))
            db.execute(delete(Favorite).where(Favorite.batch_id.in_(b_ids)))
            db.execute(delete(ActivityEvent).where(ActivityEvent.batch_id.in_(b_ids)))
            db.execute(delete(InventoryBatch).where(InventoryBatch.id.in_(b_ids)))
        if p_ids:
            db.execute(delete(Product).where(Product.id.in_(p_ids)))
        if s_ids:
            db.execute(delete(Store).where(Store.id.in_(s_ids)))
        db.execute(delete(PasswordResetCode).where(PasswordResetCode.user_id.in_(u_ids)))
        db.execute(delete(EmailLog).where(EmailLog.user_id.in_(u_ids)))
        db.execute(delete(User).where(User.id.in_(u_ids)))
        db.commit()


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as tc:
        yield tc
    _cleanup_completion_rows()


def _register_and_login(client: TestClient, role: str = "buyer", extra: dict | None = None):
    email = f"comp_{role}_{uuid.uuid4().hex[:8]}@obalai.kz"
    pw = "InitialPass2026!"
    r = client.post("/api/auth/register", json={"email": email, "password": pw, "role": role, **(extra or {})})
    assert r.status_code == 201, r.text
    l = client.post("/api/auth/login", json={"email": email, "password": pw})
    assert l.status_code == 200, l.text
    return email, {"Authorization": f"Bearer {l.json()['access_token']}"}, l.json()["user"]


def test_forgot_and_reset_password_otp_flow(client: TestClient):
    email, _, _ = _register_and_login(client, "buyer", {"full_name": "Айдана Тест"})

    # Unknown email -> 404
    missing = client.post("/api/auth/forgot-password", json={"email": "unknown_user_999@obalai.kz", "lang": "kk"})
    assert missing.status_code == 404

    # Request 6-digit reset code (local_outbox in test env)
    fp = client.post("/api/auth/forgot-password", json={"email": email, "lang": "kk"})
    assert fp.status_code == 200, fp.text
    fp_data = fp.json()
    assert fp_data["sent"] is True
    assert fp_data["delivery_mode"] == "local_outbox"
    assert fp_data["dev_code"] and len(fp_data["dev_code"]) == 6
    assert fp_data["outbox_file"] and (OUTBOX_DIR / Path(fp_data["outbox_file"]).name).exists()

    # Wrong code -> 400
    bad = client.post(
        "/api/auth/reset-password",
        json={"email": email, "code": "000000", "new_password": "RecoveredPass2026!"},
    )
    assert bad.status_code == 400

    # Correct code -> 200
    ok = client.post(
        "/api/auth/reset-password",
        json={"email": email, "code": fp_data["dev_code"], "new_password": "RecoveredPass2026!"},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["reset"] is True

    # Reusing same OTP code -> 400
    reused = client.post(
        "/api/auth/reset-password",
        json={"email": email, "code": fp_data["dev_code"], "new_password": "AnotherPass2026!"},
    )
    assert reused.status_code == 400

    # Old password fails, new password succeeds
    assert client.post("/api/auth/login", json={"email": email, "password": "InitialPass2026!"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": email, "password": "RecoveredPass2026!"}).status_code == 200


def test_email_order_receipt_custom_email_and_logs(client: TestClient):
    _, seller_h, _ = _register_and_login(
        client,
        "seller",
        {
            "full_name": "Тест Ресторан",
            "store_name": "Comp Bistro",
            "store_type": "restaurant",
            "store_city": "Алматы",
            "store_address": "Абай 10",
        },
    )
    expires = (datetime.now(timezone.utc) + timedelta(hours=10)).isoformat()
    batch = client.post(
        "/api/seller/batches",
        headers=seller_h,
        json={
            "product": {"name": "Палау Тест", "unit": "portion"},
            "quantity": "5",
            "regular_price": "3000.00",
            "discount_price": "1800.00",
            "expires_at": expires,
        },
    )
    assert batch.status_code == 201, batch.text
    batch_id = batch.json()["batch_id"]

    # Update price once so price_history also records a point for analytics tests
    upd = client.patch(
        f"/api/seller/batches/{batch_id}",
        headers=seller_h,
        json={"discount_price": "1500.00"},
    )
    assert upd.status_code == 200

    buyer_email, buyer_h, _ = _register_and_login(client, "buyer", {"full_name": "Сатып алушы"})
    checkout = client.post(
        "/api/orders/checkout",
        headers=buyer_h,
        json={
            "items": [{"batch_id": batch_id, "quantity": "2"}],
            "fulfillment_method": "pickup",
            "payment_method": "kaspi_qr_sandbox",
        },
    )
    assert checkout.status_code == 201, checkout.text
    order_id = checkout.json()["orders"][0]["id"]

    # Send order receipt email
    sent = client.post(
        f"/api/email/send-order-receipt/{order_id}",
        headers=buyer_h,
        json={"lang": "kk"},
    )
    assert sent.status_code == 200, sent.text
    log = sent.json()
    assert log["recipient_email"] == buyer_email
    assert log["email_type"] == "order_receipt"
    assert log["status"] == "sent"
    assert log["outbox_file"] and (OUTBOX_DIR / Path(log["outbox_file"]).name).exists()

    # Send custom email
    custom = client.post(
        "/api/email/send",
        headers=buyer_h,
        json={
            "recipient_email": buyer_email,
            "subject": "ObalAi WSM есебі",
            "message": "Тестілік хабарлама мәтіні.",
            "email_type": "analytics_report",
        },
    )
    assert custom.status_code == 201, custom.text

    # Verify email logs stored in PostgreSQL
    logs = client.get("/api/email/logs", headers=buyer_h)
    assert logs.status_code == 200
    assert len(logs.json()) >= 2


def test_analytics_charts_and_csv_pdf_exports(client: TestClient):
    _, seller_h, _ = _register_and_login(
        client,
        "seller",
        {
            "full_name": "Экспорт Сатушы",
            "store_name": "Export Bakery",
            "store_type": "bakery",
            "store_city": "Астана",
            "store_address": "Достық 5",
        },
    )
    expires = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
    b = client.post(
        "/api/seller/batches",
        headers=seller_h,
        json={
            "product": {"name": "Круассан сет", "unit": "piece"},
            "quantity": "4",
            "regular_price": "2400.00",
            "discount_price": "1200.00",
            "expires_at": expires,
        },
    )
    assert b.status_code == 201
    batch_id = b.json()["batch_id"]

    _, buyer_h, _ = _register_and_login(client, "buyer")
    chk = client.post(
        "/api/orders/checkout",
        headers=buyer_h,
        json={
            "items": [{"batch_id": batch_id, "quantity": "1"}],
            "fulfillment_method": "pickup",
            "payment_method": "pay_on_pickup",
        },
    )
    assert chk.status_code == 201
    order_id = chk.json()["orders"][0]["id"]

    # 1. Analytics endpoint
    an = client.get("/api/reports/analytics?scope=platform")
    assert an.status_code == 200, an.text
    ad = an.json()
    assert ad["total_active_batches"] >= 1
    assert len(ad["by_store_type"]) >= 1
    assert len(ad["price_comparison"]) >= 1

    # 2. CSV export (orders & batches) with UTF-8 BOM
    o_csv = client.get("/api/export/orders.csv", headers=buyer_h)
    assert o_csv.status_code == 200
    assert "text/csv" in o_csv.headers["content-type"]
    text_o = o_csv.content.decode("utf-8-sig")
    assert "order_code,created_at,buyer_email" in text_o
    assert "Export Bakery" in text_o

    b_csv = client.get("/api/export/batches.csv", headers=seller_h)
    assert b_csv.status_code == 200
    text_b = b_csv.content.decode("utf-8-sig")
    assert "batch_id,product_name" in text_b
    assert "Круассан сет" in text_b

    # 3. Binary PDF 1.4 receipt & summary export
    pdf_r = client.get(f"/api/export/orders/{order_id}/receipt.pdf", headers=buyer_h)
    assert pdf_r.status_code == 200
    assert pdf_r.headers["content-type"] == "application/pdf"
    assert pdf_r.content.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf_r.content

    pdf_s = client.get("/api/export/summary.pdf", headers=seller_h)
    assert pdf_s.status_code == 200
    assert pdf_s.content.startswith(b"%PDF-1.4")


def test_multilingual_catalog_and_category_filtering(client: TestClient):
    # Verify categories are localized across kk, ru, en and include drinks & bakery
    cats_kk = {c["slug"]: c for c in client.get("/api/categories?lang=kk").json()}
    cats_ru = {c["slug"]: c for c in client.get("/api/categories?lang=ru").json()}
    cats_en = {c["slug"]: c for c in client.get("/api/categories?lang=en").json()}

    assert cats_kk["drinks"]["name"] == "Сусындар"
    assert cats_ru["drinks"]["name"] == "Напитки"
    assert cats_en["drinks"]["name"] == "Drinks"
    assert cats_kk["drinks"]["active_count"] >= 1

    assert cats_kk["bakery"]["name"] == "Нан және тоқаштар"
    assert cats_ru["bakery"]["name"] == "Хлеб и выпечка"
    assert cats_en["bakery"]["name"] == "Bread & Bakery"
    assert cats_kk["bakery"]["active_count"] >= 1

    # Verify catalog product names & cities translate cleanly across kk, ru, en
    drinks_kk = client.get("/api/catalog?category=drinks&lang=kk").json()
    drinks_ru = client.get("/api/catalog?category=drinks&lang=ru").json()
    drinks_en = client.get("/api/catalog?category=drinks&lang=en").json()
    assert len(drinks_kk) >= 3
    names_kk = [b["product"]["name"] for b in drinks_kk]
    names_ru = [b["product"]["name"] for b in drinks_ru]
    names_en = [b["product"]["name"] for b in drinks_en]

    assert any("апельсин шырыны" in n.lower() for n in names_kk)
    assert any("апельсиновый сок" in n.lower() for n in names_ru)
    assert any("orange juice" in n.lower() for n in names_en)
    assert all(b["product"]["category_slug"] == "drinks" for b in drinks_en)
    assert any(b["store"]["city"] in ("Almaty", "Astana") for b in drinks_en)

    # Verify multilingual search works regardless of query language
    search_en = client.get("/api/catalog?q=orange+juice&lang=en").json()
    assert any("Orange Juice" in b["product"]["name"] for b in search_en)
    search_ru = client.get("/api/catalog?q=хлеб&lang=ru").json()
    assert len(search_ru) >= 1
    assert any("хлеб" in b["product"]["name"].lower() for b in search_ru)
