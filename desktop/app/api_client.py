from __future__ import annotations

import mimetypes
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from .i18n import ERROR_MESSAGES, get_lang


DEFAULT_API_URL = "http://127.0.0.1:8000"


class ApiError(Exception):
    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        detail: str | None = None,
        is_network_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.detail = detail
        self.is_network_error = is_network_error


def translate_api_error(error: Exception) -> str:
    table = ERROR_MESSAGES.get(get_lang(), ERROR_MESSAGES["kk"])
    if not isinstance(error, ApiError):
        return table["unexpected"]
    if error.is_network_error:
        return table["network"]

    if error.detail and error.detail in table:
        return table[error.detail]
    if error.status_code is not None and str(error.status_code) in table:
        if error.detail:
            return f"{table[str(error.status_code)]} ({error.detail})"
        return table[str(error.status_code)]
    return error.detail or table["default"]


class ObalApiClient:
    """Thin HTTP client for communicating with the FastAPI backend."""

    def __init__(
        self,
        base_url: str | None = None,
        *,
        timeout: float = 20.0,
        on_unauthorized: Callable[[], None] | None = None,
    ) -> None:
        raw_url = base_url or os.getenv("OBALAI_API_URL") or DEFAULT_API_URL
        self.base_url = raw_url.rstrip("/")
        self.timeout = timeout
        self.on_unauthorized = on_unauthorized
        self.token: str | None = None
        self.user: dict[str, Any] | None = None
        self._client = httpx.Client(base_url=self.base_url, timeout=self.timeout)
        self._image_cache: dict[str, bytes | None] = {}

    def close(self) -> None:
        self._client.close()

    def clear_session(self) -> None:
        self.token = None
        self.user = None

    def resolve_media_url(self, image_url: str | None) -> str | None:
        if not image_url:
            return None
        cleaned = image_url.strip()
        if not cleaned:
            return None
        if cleaned.startswith(("http://", "https://")):
            return cleaned
        if cleaned.startswith("/"):
            return f"{self.base_url}{cleaned}"
        return f"{self.base_url}/{cleaned}"

    def fetch_image_bytes(self, image_url: str | None) -> bytes | None:
        full_url = self.resolve_media_url(image_url)
        if not full_url:
            return None
        if full_url in self._image_cache:
            return self._image_cache[full_url]
        try:
            resp = self._client.get(full_url, timeout=5.0)
            if resp.is_success and resp.content:
                self._image_cache[full_url] = resp.content
                return resp.content
        except httpx.HTTPError:
            pass
        self._image_cache[full_url] = None
        return None

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        files: Any = None,
        authorized: bool = False,
        idempotency_key: str | None = None,
    ) -> Any:
        headers: dict[str, str] = {"Accept": "application/json"}
        request_token = self.token if authorized else None
        if request_token:
            headers["Authorization"] = f"Bearer {request_token}"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        try:
            response = self._client.request(
                method,
                path,
                json=json_body,
                params=params,
                files=files,
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise ApiError("Network error", is_network_error=True) from exc

        if not response.is_success:
            detail: str | None = None
            try:
                payload = response.json()
                raw_detail = payload.get("detail")
                if isinstance(raw_detail, str):
                    detail = raw_detail
                elif isinstance(raw_detail, list) and raw_detail:
                    first = raw_detail[0]
                    if isinstance(first, dict) and first.get("msg"):
                        detail = str(first["msg"])
            except ValueError:
                detail = None

            if response.status_code == 401 and request_token and request_token == self.token:
                self.clear_session()
                if self.on_unauthorized is not None:
                    self.on_unauthorized()

            raise ApiError(
                detail or f"HTTP {response.status_code}",
                status_code=response.status_code,
                detail=detail,
            )

        return response.json()

    # ==================== HEALTH & AUTH ====================

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def register(
        self,
        email: str,
        password: str,
        role: str,
        *,
        full_name: str | None = None,
        phone: str | None = None,
        store_name: str | None = None,
        store_type: str | None = None,
        store_city: str | None = None,
        store_address: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "email": email.strip(),
            "password": password,
            "role": role,
        }
        if full_name and full_name.strip():
            body["full_name"] = full_name.strip()
        if phone and phone.strip():
            body["phone"] = phone.strip()
        if role == "seller" and store_name and store_city and store_address:
            body["store_name"] = store_name.strip()
            body["store_type"] = store_type or "restaurant"
            body["store_city"] = store_city.strip()
            body["store_address"] = store_address.strip()
        return self._request("POST", "/api/auth/register", json_body=body)

    def login(self, email: str, password: str) -> dict[str, Any]:
        result = self._request(
            "POST",
            "/api/auth/login",
            json_body={"email": email.strip(), "password": password},
        )
        self.token = result["access_token"]
        self.user = result["user"]
        return result

    def me(self) -> dict[str, Any]:
        user = self._request("GET", "/api/auth/me", authorized=True)
        self.user = user
        return user

    def update_me(
        self,
        *,
        full_name: str | None = None,
        phone: str | None = None,
        default_delivery_address: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "full_name": full_name.strip() if full_name else None,
            "phone": phone.strip() if phone else None,
            "default_delivery_address": default_delivery_address.strip() if default_delivery_address else None,
        }
        user = self._request("PATCH", "/api/auth/me", authorized=True, json_body=body)
        self.user = user
        return user

    def change_password(self, current_password: str, new_password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/auth/change-password",
            authorized=True,
            json_body={
                "current_password": current_password,
                "new_password": new_password,
            },
        )

    # ==================== CATALOG & CATEGORIES ====================

    def list_categories(self, *, lang: str | None = None) -> list[dict[str, Any]]:
        return self._request("GET", "/api/categories", params={"lang": lang or get_lang()})

    def list_catalog(
        self,
        *,
        q: str = "",
        city: str = "",
        store_type: str | None = None,
        category: str | None = None,
        unit: str | None = None,
        max_price: str | None = None,
        min_discount: int | None = None,
        sort: str = "expires_asc",
        lang: str | None = None,
        limit: int = 24,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "limit": limit,
            "offset": offset,
            "sort": sort,
            "lang": lang or get_lang(),
        }
        cleaned = q.strip()
        if cleaned:
            params["q"] = cleaned
        cleaned_city = city.strip()
        if cleaned_city:
            params["city"] = cleaned_city
        if store_type:
            params["store_type"] = store_type
        if category:
            params["category"] = category
        if unit:
            params["unit"] = unit
        if max_price is not None and str(max_price).strip():
            params["max_price"] = str(max_price).strip()
        if min_discount is not None and min_discount > 0:
            params["min_discount"] = min_discount
        return self._request("GET", "/api/catalog", params=params)

    def get_catalog_batch(self, batch_id: str, *, lang: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/api/catalog/{batch_id}", params={"lang": lang or get_lang()})

    # ==================== FAVORITES & WSM ====================

    def list_favorites(self, *, lang: str | None = None) -> list[dict[str, Any]]:
        return self._request("GET", "/api/favorites", authorized=True, params={"lang": lang or get_lang()})

    def add_favorite(self, batch_id: str) -> dict[str, Any]:
        return self._request("POST", f"/api/favorites/{batch_id}", authorized=True)

    def remove_favorite(self, batch_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/favorites/{batch_id}", authorized=True)

    def compare_wsm(
        self,
        batch_ids: list[str],
        *,
        weights: dict[str, str] | None = None,
        lang: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"batch_ids": batch_ids}
        if weights is not None:
            body["weights"] = weights
        return self._request("POST", "/api/compare/wsm", params={"lang": lang or get_lang()}, json_body=body)

    # ==================== AI ECOSYSTEM ====================

    def record_batch_view(self, batch_id: str) -> dict[str, Any]:
        return self._request("POST", f"/api/ai/events/view/{batch_id}", authorized=True)

    def get_ai_highlights(self, *, lang: str | None = None, limit: int = 4) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/ai/highlights",
            params={"lang": lang or get_lang(), "limit": limit},
        )

    def get_buyer_recommendations(self, *, limit: int = 4, lang: str | None = None) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/ai/recommendations",
            authorized=True,
            params={"limit": limit, "lang": lang or get_lang()},
        )

    def ask_ai_assistant(
        self,
        *,
        query: str,
        lang: str | None = None,
        max_budget: str | None = None,
        store_type: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "query": query.strip(),
            "lang": lang or get_lang(),
        }
        if max_budget is not None and str(max_budget).strip():
            body["max_budget"] = str(max_budget).strip()
        if store_type:
            body["store_type"] = store_type
        return self._request(
            "POST",
            "/api/ai/assistant",
            authorized=bool(self.token),
            json_body=body,
        )

    def get_seller_ai_insights(self, *, lang: str | None = None) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/ai/seller/insights",
            authorized=True,
            params={"lang": lang or get_lang()},
        )

    # ==================== ORDERS & MULTI-STORE CHECKOUT ====================

    def create_reservation(
        self,
        *,
        batch_id: str,
        quantity: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/orders",
            authorized=True,
            idempotency_key=idempotency_key,
            json_body={"batch_id": batch_id, "quantity": quantity},
        )

    def checkout_cart(
        self,
        *,
        items: list[dict[str, str]],
        fulfillment_method: str,
        delivery_address: str | None = None,
        delivery_phone: str | None = None,
        payment_method: str = "pay_on_pickup",
        sandbox_card: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "items": items,
            "fulfillment_method": fulfillment_method,
            "payment_method": payment_method,
        }
        if fulfillment_method == "delivery":
            payload["delivery_address"] = (delivery_address or "").strip()
        if delivery_phone and delivery_phone.strip():
            payload["delivery_phone"] = delivery_phone.strip()
        if payment_method == "card_sandbox" and sandbox_card is not None:
            payload["sandbox_card"] = sandbox_card
        return self._request(
            "POST",
            "/api/orders/checkout",
            authorized=True,
            json_body=payload,
        )

    def list_buyer_orders(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/orders",
            authorized=True,
            params={"limit": limit, "offset": offset},
        )

    def cancel_buyer_order(self, order_id: str) -> dict[str, Any]:
        return self._request("PATCH", f"/api/orders/{order_id}/cancel", authorized=True)

    # ==================== SELLER PORTAL & UPLOADS ====================

    def get_seller_store(self) -> dict[str, Any] | None:
        try:
            return self._request("GET", "/api/seller/store", authorized=True)
        except ApiError as exc:
            if exc.status_code == 404:
                return None
            raise

    def create_seller_store(
        self,
        *,
        name: str,
        store_type: str = "restaurant",
        city: str,
        address: str,
        description: str | None = None,
        phone: str | None = None,
        working_hours: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": name.strip(),
            "store_type": store_type or "restaurant",
            "city": city.strip(),
            "address": address.strip(),
        }
        if description and description.strip():
            payload["description"] = description.strip()
        if phone and phone.strip():
            payload["phone"] = phone.strip()
        if working_hours and working_hours.strip():
            payload["working_hours"] = working_hours.strip()
        return self._request("POST", "/api/seller/store", authorized=True, json_body=payload)

    def update_seller_store(
        self,
        *,
        name: str | None = None,
        store_type: str | None = None,
        city: str | None = None,
        address: str | None = None,
        description: str | None = None,
        phone: str | None = None,
        working_hours: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if name is not None and name.strip():
            payload["name"] = name.strip()
        if store_type is not None:
            payload["store_type"] = store_type
        if city is not None and city.strip():
            payload["city"] = city.strip()
        if address is not None and address.strip():
            payload["address"] = address.strip()
        if description is not None:
            payload["description"] = description.strip() or None
        if phone is not None:
            payload["phone"] = phone.strip() or None
        if working_hours is not None:
            payload["working_hours"] = working_hours.strip() or None
        return self._request("PATCH", "/api/seller/store", authorized=True, json_body=payload)

    def upload_image(self, file_path: str) -> dict[str, Any]:
        path = Path(file_path)
        guessed, _ = mimetypes.guess_type(str(path))
        ext = path.suffix.lower()
        if ext in (".jpg", ".jpeg"):
            content_type = "image/jpeg"
        elif ext == ".png":
            content_type = "image/png"
        elif ext == ".webp":
            content_type = "image/webp"
        else:
            content_type = guessed or "image/jpeg"
        data = path.read_bytes()
        files = {"file": (path.name, data, content_type)}
        return self._request("POST", "/api/uploads/image", files=files, authorized=True)

    def publish_batch(
        self,
        *,
        product_name: str,
        unit: str,
        description: str | None,
        quantity: str,
        regular_price: str,
        discount_price: str,
        expires_at_iso: str,
        image_url: str | None = None,
        category_slug: str | None = None,
    ) -> dict[str, Any]:
        product_body: dict[str, Any] = {
            "name": product_name.strip(),
            "unit": unit,
            "description": description.strip() if description and description.strip() else None,
        }
        if image_url and image_url.strip():
            product_body["image_url"] = image_url.strip()
        if category_slug and category_slug.strip():
            product_body["category_slug"] = category_slug.strip()
        return self._request(
            "POST",
            "/api/seller/batches",
            authorized=True,
            json_body={
                "product": product_body,
                "quantity": quantity,
                "regular_price": regular_price,
                "discount_price": discount_price,
                "expires_at": expires_at_iso,
            },
        )

    def list_seller_batches(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/seller/batches", authorized=True)

    def update_seller_batch(
        self,
        batch_id: str,
        *,
        status: str | None = None,
        regular_price: str | None = None,
        discount_price: str | None = None,
        quantity_available: str | None = None,
        expires_at_iso: str | None = None,
        name: str | None = None,
        description: str | None = None,
        unit: str | None = None,
        image_url: str | None = None,
        category_slug: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if status is not None:
            payload["status"] = status
        if regular_price is not None:
            payload["regular_price"] = regular_price
        if discount_price is not None:
            payload["discount_price"] = discount_price
        if quantity_available is not None:
            payload["quantity_available"] = quantity_available
        if expires_at_iso is not None:
            payload["expires_at"] = expires_at_iso
        if name is not None:
            payload["name"] = name.strip()
        if description is not None:
            payload["description"] = description.strip()
        if unit is not None:
            payload["unit"] = unit
        if image_url is not None and image_url.strip():
            payload["image_url"] = image_url.strip()
        if category_slug is not None and category_slug.strip():
            payload["category_slug"] = category_slug.strip()
        return self._request(
            "PATCH",
            f"/api/seller/batches/{batch_id}",
            authorized=True,
            json_body=payload,
        )

    def delete_seller_batch(self, batch_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/seller/batches/{batch_id}", authorized=True)

    def list_seller_orders(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/seller/orders",
            authorized=True,
            params={"limit": limit, "offset": offset},
        )

    def accept_seller_order(self, order_id: str) -> dict[str, Any]:
        return self._request("PATCH", f"/api/seller/orders/{order_id}/accept", authorized=True)

    def reject_seller_order(self, order_id: str) -> dict[str, Any]:
        return self._request("PATCH", f"/api/seller/orders/{order_id}/reject", authorized=True)

    def mark_seller_order_ready(self, order_id: str) -> dict[str, Any]:
        return self._request("PATCH", f"/api/seller/orders/{order_id}/ready", authorized=True)

    def complete_seller_order(self, order_id: str) -> dict[str, Any]:
        return self._request("PATCH", f"/api/seller/orders/{order_id}/complete", authorized=True)

    # ==================== ADMIN PANEL ====================

    def get_admin_stats(self) -> dict[str, Any]:
        return self._request("GET", "/api/admin/stats", authorized=True)

    def list_admin_users(self, *, role: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if role:
            params["role"] = role
        return self._request("GET", "/api/admin/users", authorized=True, params=params)

    def set_admin_user_status(self, user_id: str, is_active: bool) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/admin/users/{user_id}/status",
            authorized=True,
            json_body={"is_active": is_active},
        )

    def list_admin_stores(self, *, limit: int = 100) -> list[dict[str, Any]]:
        return self._request("GET", "/api/admin/stores", authorized=True, params={"limit": limit})

    def set_admin_store_status(self, store_id: str, is_active: bool) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/admin/stores/{store_id}/status",
            authorized=True,
            json_body={"is_active": is_active},
        )

    def list_admin_batches(self, *, limit: int = 100) -> list[dict[str, Any]]:
        return self._request("GET", "/api/admin/batches", authorized=True, params={"limit": limit})

    def delete_admin_batch(self, batch_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/admin/batches/{batch_id}", authorized=True)

    def list_admin_orders(self, *, limit: int = 100) -> list[dict[str, Any]]:
        return self._request("GET", "/api/admin/orders", authorized=True, params={"limit": limit})

    # ==================== EMAIL, PASSWORD RESET, ANALYTICS & EXPORT ====================

    def forgot_password(self, email: str, *, lang: str | None = None) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/auth/forgot-password",
            json_body={"email": email, "lang": lang or get_lang()},
        )

    def reset_password(self, email: str, code: str, new_password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/auth/reset-password",
            json_body={"email": email, "code": code, "new_password": new_password},
        )

    def send_order_receipt_email(
        self,
        order_id: str,
        *,
        recipient_email: str | None = None,
        lang: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"lang": lang or get_lang()}
        if recipient_email:
            body["recipient_email"] = recipient_email
        return self._request(
            "POST",
            f"/api/email/send-order-receipt/{order_id}",
            authorized=True,
            json_body=body,
        )

    def send_custom_email(
        self,
        *,
        recipient_email: str,
        subject: str,
        message: str,
        email_type: str = "custom",
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/email/send",
            authorized=True,
            json_body={
                "recipient_email": recipient_email,
                "subject": subject,
                "message": message,
                "email_type": email_type,
            },
        )

    def list_email_logs(self, *, limit: int = 30) -> list[dict[str, Any]]:
        return self._request("GET", "/api/email/logs", authorized=True, params={"limit": limit})

    def get_analytics(self, *, scope: str = "platform") -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/reports/analytics",
            authorized=bool(self.token),
            params={"scope": scope},
        )

    def download_bytes(self, path: str) -> bytes:
        headers: dict[str, str] = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            response = self._client.get(path, headers=headers)
        except httpx.HTTPError as exc:
            raise ApiError(str(exc), is_network_error=True) from exc
        if response.status_code >= 400:
            detail = response.text[:240]
            try:
                body = response.json()
                if isinstance(body, dict) and isinstance(body.get("detail"), str):
                    detail = body["detail"]
            except ValueError:
                pass
            raise ApiError(detail, status_code=response.status_code, detail=detail)
        return response.content
