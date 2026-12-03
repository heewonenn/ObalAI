from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, select

from app.create_admin import ensure_admin
from app.database import SessionLocal
from app.main import app
from app.models import ActivityEvent, Favorite, InventoryBatch, Order, OrderItem, PriceHistory, Product, Store, User


def _cleanup_upgrade_test_rows() -> None:
    with SessionLocal() as db:
        u_ids = list(
            db.scalars(
                select(User.id).where(User.email.startswith("upg_") | User.email.startswith("admin_test_"))
            ).all()
        )
        if not u_ids:
            return
        s_ids = list(db.scalars(select(Store.id).where(Store.owner_user_id.in_(u_ids))).all())
        b_ids = (
            list(db.scalars(select(InventoryBatch.id).where(InventoryBatch.store_id.in_(s_ids))).all())
            if s_ids
            else []
        )
        p_ids = (
            list(db.scalars(select(InventoryBatch.product_id).where(InventoryBatch.id.in_(b_ids))).all())
            if b_ids
            else []
        )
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
        db.execute(delete(ActivityEvent).where(ActivityEvent.user_id.in_(u_ids)))
        db.execute(delete(Favorite).where(Favorite.user_id.in_(u_ids)))
        db.execute(delete(PriceHistory).where(PriceHistory.changed_by_user_id.in_(u_ids)))
        db.execute(delete(User).where(User.id.in_(u_ids)))
        db.commit()


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as tc:
        yield tc
    _cleanup_upgrade_test_rows()


def _register_and_login(
    client: TestClient,
    role: str = "buyer",
    extra: dict | None = None,
) -> tuple[str, dict[str, str], dict]:
    email = f"upg_{role}_{uuid.uuid4().hex[:8]}@obalai.kz"
    password = "UpgradePass2026!"
    body = {"email": email, "password": password, "role": role, **(extra or {})}
    reg = client.post("/api/auth/register", json=body)
    assert reg.status_code == 201, reg.text
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return email, {"Authorization": f"Bearer {token}"}, login.json()["user"]


def test_profile_update_and_password_change(client: TestClient):
    email, headers, _ = _register_and_login(client, "buyer", {"full_name": "Айдана", "phone": "+77010001122"})
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Айдана"
    assert me.json()["phone"] == "+77010001122"

    upd = client.patch(
        "/api/auth/me",
        headers=headers,
        json={"full_name": "Айдана Манарбек", "phone": "+77019998877", "default_delivery_address": "Алматы, Абая 10"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Айдана Манарбек"
    assert upd.json()["default_delivery_address"] == "Алматы, Абая 10"

    bad_pw = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPassword!", "new_password": "NewStrongPass2026!"},
    )
    assert bad_pw.status_code == 400

    ok_pw = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "UpgradePass2026!", "new_password": "NewStrongPass2026!"},
    )
    assert ok_pw.status_code == 200
    assert ok_pw.json()["changed"] is True

    assert client.post("/api/auth/login", json={"email": email, "password": "UpgradePass2026!"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": email, "password": "NewStrongPass2026!"}).status_code == 200


def test_seller_restaurant_registration_categories_upload_and_batch_crud(client: TestClient):
    cats = client.get("/api/categories")
    assert cats.status_code == 200
    slugs = {c["slug"] for c in cats.json()}
    assert "restaurant-meals" in slugs
    assert "bakery" in slugs

    # Seller registers directly with restaurant details
    _, seller_headers, _ = _register_and_login(
        client,
        "seller",
        {
            "full_name": "Chef Arman",
            "phone": "+77015551234",
            "store_name": "Test Nomad Restaurant",
            "store_type": "restaurant",
            "store_city": "Алматы",
            "store_address": "Достық 55",
        },
    )
    store = client.get("/api/seller/store", headers=seller_headers)
    assert store.status_code == 200
    assert store.json()["store_type"] == "restaurant"
    assert store.json()["name"] == "Test Nomad Restaurant"

    # Update store info
    upd_store = client.patch(
        "/api/seller/store",
        headers=seller_headers,
        json={"working_hours": "10:00 - 23:00", "description": "Authentic Kazakh restaurant"},
    )
    assert upd_store.status_code == 200
    assert upd_store.json()["working_hours"] == "10:00 - 23:00"

    # Upload real minimal PNG image + reject spoofed non-image
    bad_up = client.post(
        "/api/uploads/image",
        headers=seller_headers,
        files={"file": ("evil.png", b"not-a-real-png", "image/png")},
    )
    assert bad_up.status_code == 422

    # Valid 1x1 PNG bytes
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    up = client.post(
        "/api/uploads/image",
        headers=seller_headers,
        files={"file": ("dish.png", png_bytes, "image/png")},
    )
    assert up.status_code == 201
    img_url = up.json()["image_url"]
    assert img_url.startswith("/static/uploads/")

    exp = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
    created = client.post(
        "/api/seller/batches",
        headers=seller_headers,
        json={
            "product": {
                "name": f"Plov Special {uuid.uuid4().hex[:5]}",
                "unit": "portion",
                "description": "Hot restaurant plov",
                "image_url": img_url,
                "category_slug": "restaurant-meals",
            },
            "quantity": "5",
            "regular_price": "3200.00",
            "discount_price": "1800.00",
            "expires_at": exp,
        },
    )
    assert created.status_code == 201, created.text
    batch = created.json()
    assert batch["product"]["image_url"] == img_url
    assert batch["product"]["category_slug"] == "restaurant-meals"
    assert batch["store"]["store_type"] == "restaurant"

    # Filter catalog by store_type and category
    cat_res = client.get("/api/catalog", params={"store_type": "restaurant", "category": "restaurant-meals"})
    assert cat_res.status_code == 200
    assert any(item["batch_id"] == batch["batch_id"] for item in cat_res.json())

    # Full edit + delete clean batch
    edited = client.patch(
        f"/api/seller/batches/{batch['batch_id']}",
        headers=seller_headers,
        json={"name": "Plov Deluxe", "quantity_available": "7"},
    )
    assert edited.status_code == 200
    assert edited.json()["product"]["name"] == "Plov Deluxe"
    assert Decimal(edited.json()["quantity_available"]) == Decimal("7")

    deleted = client.delete(f"/api/seller/batches/{batch['batch_id']}", headers=seller_headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_multi_store_checkout_sandbox_payment_and_buyer_cancel(client: TestClient):
    _, s1_h, _ = _register_and_login(
        client,
        "seller",
        {"store_name": "Restaurant Alpha", "store_type": "restaurant", "store_city": "Алматы", "store_address": "Абая 1"},
    )
    _, s2_h, _ = _register_and_login(
        client,
        "seller",
        {"store_name": "Bakery Beta", "store_type": "bakery", "store_city": "Алматы", "store_address": "Абая 2"},
    )
    _, buyer_h, _ = _register_and_login(client, "buyer", {"phone": "+77012223344"})

    exp = (datetime.now(timezone.utc) + timedelta(hours=10)).isoformat()
    b1 = client.post(
        "/api/seller/batches",
        headers=s1_h,
        json={
            "product": {"name": "Alpha Plov", "unit": "portion"},
            "quantity": "4",
            "regular_price": "3000.00",
            "discount_price": "1500.00",
            "expires_at": exp,
        },
    ).json()
    b2 = client.post(
        "/api/seller/batches",
        headers=s2_h,
        json={
            "product": {"name": "Beta Croissant", "unit": "piece"},
            "quantity": "4",
            "regular_price": "1200.00",
            "discount_price": "600.00",
            "expires_at": exp,
        },
    ).json()

    # Invalid card fails Luhn validation
    bad_card = client.post(
        "/api/orders/checkout",
        headers=buyer_h,
        json={
            "fulfillment_method": "delivery",
            "delivery_address": "Алматы, Сатпаева 22",
            "delivery_phone": "+77012223344",
            "payment_method": "card_sandbox",
            "sandbox_card": {"card_number": "4111 1111 1111 1112", "card_expiry": "12/28", "card_cvc": "123"},
            "items": [{"batch_id": b1["batch_id"], "quantity": "1"}],
        },
    )
    assert bad_card.status_code == 422

    # Valid multi-store checkout with Luhn test card (4242...4242) -> creates 2 separate orders!
    res = client.post(
        "/api/orders/checkout",
        headers=buyer_h,
        json={
            "fulfillment_method": "delivery",
            "delivery_address": "Алматы, Сатпаева 22",
            "delivery_phone": "+77012223344",
            "payment_method": "card_sandbox",
            "sandbox_card": {"card_number": "4242 4242 4242 4242", "card_expiry": "12/28", "card_cvc": "424"},
            "items": [
                {"batch_id": b1["batch_id"], "quantity": "2"},  # 3000 KZT -> free delivery!
                {"batch_id": b2["batch_id"], "quantity": "1"},  # 600 KZT -> +500 KZT delivery
            ],
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert len(body["orders"]) == 2
    assert body["errors"] == []
    assert body["payment_mode"] == "sandbox"
    assert Decimal(body["total_delivery_fee"]) == Decimal("500.00")
    assert Decimal(body["grand_total"]) == Decimal("4100.00")
    for ord_obj in body["orders"]:
        assert ord_obj["payment_status"] == "paid_sandbox"
        assert ord_obj["payment_reference"].startswith("PAY-CARD-")

    # Buyer cancels one reserved order -> stock restored + refunded
    cancel_id = body["orders"][0]["id"]
    cancelled = client.patch(f"/api/orders/{cancel_id}/cancel", headers=buyer_h)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["payment_status"] == "refunded"


def test_admin_rbac_moderation_and_ai_endpoints(client: TestClient):
    _, buyer_h, buyer_u = _register_and_login(client, "buyer")
    _, seller_h, _ = _register_and_login(
        client,
        "seller",
        {"store_name": "AI Bistro", "store_type": "restaurant", "store_city": "Алматы", "store_address": "Абая 99"},
    )
    # Non-admin blocked from /api/admin/*
    assert client.get("/api/admin/stats", headers=buyer_h).status_code == 403
    assert client.get("/api/admin/users", headers=seller_h).status_code == 403

    # Create admin via safe backend utility (never via /register)
    admin_email = f"admin_test_{uuid.uuid4().hex[:6]}@obalai.kz"
    admin_pw = "AdminStrong2026!"
    ensure_admin(admin_email, admin_pw, "Super Admin")
    adm_login = client.post("/api/auth/login", json={"email": admin_email, "password": admin_pw})
    assert adm_login.status_code == 200
    admin_h = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

    stats = client.get("/api/admin/stats", headers=admin_h)
    assert stats.status_code == 200
    assert stats.json()["total_users"] >= 3

    # Ban and unban buyer
    ban = client.patch(f"/api/admin/users/{buyer_u['id']}/status", headers=admin_h, json={"is_active": False})
    assert ban.status_code == 200
    assert ban.json()["is_active"] is False
    assert client.get("/api/auth/me", headers=buyer_h).status_code == 403

    unban = client.patch(f"/api/admin/users/{buyer_u['id']}/status", headers=admin_h, json={"is_active": True})
    assert unban.status_code == 200
    assert client.get("/api/auth/me", headers=buyer_h).status_code == 200

    # Publish a soon-expiring restaurant batch and verify AI Highlights, AI Assistant, and Seller AI!
    exp_soon = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()
    client.post(
        "/api/seller/batches",
        headers=seller_h,
        json={
            "product": {"name": "Шеф-палау мейрамхана", "unit": "portion", "description": "Ыстық палау"},
            "quantity": "6",
            "regular_price": "3000.00",
            "discount_price": "2100.00",
            "expires_at": exp_soon,
        },
    )

    hl = client.get("/api/ai/highlights", params={"lang": "ru"})
    assert hl.status_code == 200
    assert len(hl.json()["items"]) >= 1

    assist = client.post(
        "/api/ai/assistant",
        headers=buyer_h,
        json={"query": "Собери ужин из ресторана до 2500 ₸", "lang": "ru"},
    )
    assert assist.status_code == 200
    assert len(assist.json()["picks"]) >= 1
    assert assist.json()["detected_budget_kzt"] == 2500

    seller_ai = client.get("/api/ai/seller/insights", headers=seller_h, params={"lang": "ru"})
    assert seller_ai.status_code == 200
    ins = seller_ai.json()["insights"]
    assert len(ins) == 1
    assert ins[0]["risk_level"] == "high"
    assert ins[0]["action"] == "lower_price"
    assert Decimal(ins[0]["recommended_discount_price"]) < Decimal("2100.00")
