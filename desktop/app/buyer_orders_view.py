from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .charts_widget import export_order_receipt_pdf_unicode
from .formatting import (
    format_datetime,
    format_money,
    format_quantity,
    fulfillment_label,
    order_status_label,
    payment_method_label,
    payment_status_label,
    store_type_label,
    to_decimal,
    unit_label,
)
from .i18n import t
from .widgets import FeedbackBanner, FormSymbol, SiteFooter, repolish


ORDERS_PAGE_SIZE = 50


class BuyerOrdersView(QWidget):
    """Authenticated buyer's order history with fulfillment, payment badges, and Cancel action."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_request_auth: Callable[[str, str], None],
        on_back_to_catalog: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_request_auth = on_request_auth
        self.on_back_to_catalog = on_back_to_catalog
        self.orders: list[dict[str, Any]] = []
        self.orders_offset = 0
        self.orders_has_more = False
        self.cancelling_ids: set[str] = set()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        page_wrap = QHBoxLayout(page)
        page_wrap.setContentsMargins(32, 24, 32, 24)
        page_wrap.setAlignment(Qt.AlignmentFlag.AlignTop)

        content = QWidget()
        content.setMaximumWidth(1160)
        root = QVBoxLayout(content)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)

        self.back_btn: QPushButton | None = None
        if self.on_back_to_catalog is not None:
            self.back_btn = QPushButton(t("back_to_catalog"))
            self.back_btn.setProperty("variant", "link")
            self.back_btn.clicked.connect(self.on_back_to_catalog)
            root.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.heading = QLabel(t("orders_title"))
        self.heading.setObjectName("pageTitle")
        self.subtitle = QLabel(t("orders_subtitle"))
        self.subtitle.setObjectName("mutedText")
        self.subtitle.setWordWrap(True)
        root.addWidget(self.heading)
        root.addWidget(self.subtitle)

        self.gate_card = QFrame()
        self.gate_card.setObjectName("surfaceCard")
        self.gate_card.setMaximumWidth(700)
        gate_layout = QVBoxLayout(self.gate_card)
        gate_layout.setContentsMargins(26, 24, 26, 24)
        gate_layout.setSpacing(12)
        gate_layout.addWidget(FormSymbol("↗"))
        self.gate_title = QLabel(t("orders_gate_title"))
        self.gate_title.setObjectName("sectionTitle")
        self.gate_message = QLabel(t("orders_gate_guest"))
        self.gate_message.setObjectName("mutedText")
        self.gate_message.setWordWrap(True)
        gate_buttons = QHBoxLayout()
        self.gate_login_btn = QPushButton(t("auth_submit_login"))
        self.gate_login_btn.setProperty("variant", "primary")
        self.gate_login_btn.clicked.connect(lambda: self.on_request_auth("login", "buyer"))
        self.gate_register_btn = QPushButton(t("checkout_guest_register"))
        self.gate_register_btn.clicked.connect(lambda: self.on_request_auth("register", "buyer"))
        gate_buttons.addWidget(self.gate_login_btn)
        gate_buttons.addWidget(self.gate_register_btn)
        gate_buttons.addStretch(1)
        gate_layout.addWidget(self.gate_title)
        gate_layout.addWidget(self.gate_message)
        gate_layout.addLayout(gate_buttons)
        root.addWidget(self.gate_card)

        self.workspace = QWidget()
        workspace_layout = QVBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(12)

        orders_card = QFrame()
        orders_card.setObjectName("surfaceCard")
        orders_layout = QVBoxLayout(orders_card)
        orders_layout.setContentsMargins(20, 18, 20, 18)
        orders_layout.setSpacing(12)
        header = QHBoxLayout()
        self.section_title = QLabel(t("orders_section_title"))
        self.section_title.setObjectName("sectionTitle")
        self.export_csv_btn = QPushButton("📊 CSV экспорт")
        self.export_csv_btn.clicked.connect(self._export_orders_csv)
        self.refresh_btn = QPushButton(t("refresh"))
        self.refresh_btn.clicked.connect(lambda: self.load_orders(append=False))
        header.addWidget(self.section_title)
        header.addStretch(1)
        header.addWidget(self.export_csv_btn)
        header.addWidget(self.refresh_btn)
        orders_layout.addLayout(header)

        self.state = FeedbackBanner()
        self.action_feedback = FeedbackBanner()
        orders_layout.addWidget(self.state)
        orders_layout.addWidget(self.action_feedback)
        self.orders_container = QVBoxLayout()
        self.orders_container.setSpacing(10)
        orders_layout.addLayout(self.orders_container)
        self.more_btn = QPushButton(t("show_more"))
        self.more_btn.setVisible(False)
        self.more_btn.clicked.connect(lambda: self.load_orders(append=True))
        orders_layout.addWidget(self.more_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        workspace_layout.addWidget(orders_card)
        root.addWidget(self.workspace)

        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        page_wrap.addStretch(1)
        page_wrap.addWidget(content, stretch=100)
        page_wrap.addStretch(1)
        scroll.setWidget(page)
        outer.addWidget(scroll)

    def retranslate_ui(self) -> None:
        if self.back_btn is not None:
            self.back_btn.setText(t("back_to_catalog"))
        self.heading.setText(t("orders_title"))
        self.subtitle.setText(t("orders_subtitle"))
        self.gate_title.setText(t("orders_gate_title"))
        self.gate_register_btn.setText(t("checkout_guest_register"))
        self.section_title.setText(t("orders_section_title"))
        self.refresh_btn.setText(t("refresh"))
        self.more_btn.setText(t("show_more"))
        self.footer.retranslate_ui()
        if self.orders:
            self._render_orders()

    def reset_state(self) -> None:
        self.orders = []
        self.orders_offset = 0
        self.orders_has_more = False
        self.cancelling_ids.clear()
        self.state.clear()
        self.action_feedback.clear()
        self._clear_order_widgets()

    def refresh(self) -> None:
        user = self.api.user
        is_buyer = user is not None and user.get("role") == "buyer"
        self.gate_card.setVisible(not is_buyer)
        self.workspace.setVisible(is_buyer)
        if not is_buyer:
            if user is not None:
                self.gate_message.setText(t("orders_gate_wrong_role"))
                self.gate_login_btn.setText(t("card_switch_buyer"))
            else:
                self.gate_message.setText(t("orders_gate_guest"))
                self.gate_login_btn.setText(t("auth_submit_login"))
            return
        self.load_orders(append=False)

    def _clear_order_widgets(self) -> None:
        while self.orders_container.count():
            item = self.orders_container.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def load_orders(self, *, append: bool = False) -> list[dict[str, Any]]:
        if not self.api.user or self.api.user.get("role") != "buyer":
            return []
        offset = self.orders_offset if append else 0
        self.refresh_btn.setDisabled(True)
        self.more_btn.setDisabled(True)
        if not self.orders or not append:
            self.state.set_message(t("orders_loading"), "")
        try:
            page = self.api.list_buyer_orders(limit=ORDERS_PAGE_SIZE, offset=offset)
        except ApiError as exc:
            self.refresh_btn.setDisabled(False)
            self.more_btn.setDisabled(False)
            self.state.set_message(translate_api_error(exc), "error")
            return self.orders

        merged = {str(order["id"]): order for order in (self.orders if append else [])}
        for order in page:
            merged[str(order["id"])] = order
        self.orders = list(merged.values())
        self.orders_offset = offset + len(page)
        self.orders_has_more = len(page) == ORDERS_PAGE_SIZE
        self._render_orders()
        if self.orders:
            self.state.clear()
        else:
            self.state.set_message(t("orders_empty"), "")
        self.refresh_btn.setDisabled(False)
        self.more_btn.setVisible(self.orders_has_more)
        self.more_btn.setDisabled(False)
        return self.orders

    def _render_orders(self) -> None:
        self._clear_order_widgets()
        for order in self.orders:
            card = QFrame()
            card.setObjectName("orderCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(16, 14, 16, 14)
            layout.setSpacing(6)

            order_id = str(order["id"])
            code = f"OB-{order_id[:8].upper()}"
            currency = order.get("currency", "KZT")
            status = order["status"]
            pay_status = order.get("payment_status", "unpaid")
            pay_method = order.get("payment_method", "pay_on_pickup")
            fulfillment = order.get("fulfillment_method", "pickup")

            head = QHBoxLayout()
            head.setSpacing(8)
            title = QLabel(t("orders_card_title", code=code))
            title.setObjectName("productTitle")
            head.addWidget(title)
            head.addStretch(1)

            pay_pill = QLabel(payment_status_label(pay_status))
            pay_pill.setObjectName("paymentPill")
            pay_pill.setProperty("payStatus", pay_status)
            repolish(pay_pill)
            head.addWidget(pay_pill)

            pill = QLabel(order_status_label(status))
            pill.setObjectName("statusPill")
            pill.setProperty("orderStatus", status)
            repolish(pill)
            head.addWidget(pill)
            layout.addLayout(head)

            store = order.get("store", {})
            store_parts = [
                store.get("name"),
                store_type_label(store.get("store_type")) if store.get("store_type") else None,
                store.get("city"),
                store.get("address"),
            ]
            store_text = " · ".join(v for v in store_parts if v)
            if store_text:
                store_label = QLabel(store_text)
                store_label.setObjectName("mutedText")
                store_label.setWordWrap(True)
                layout.addWidget(store_label)

            fulfill_parts = [
                fulfillment_label(fulfillment),
                payment_method_label(pay_method),
            ]
            if order.get("payment_reference"):
                fulfill_parts.append(t("confirm_payment_ref", ref=order["payment_reference"]))
            fulfill_lbl = QLabel(" · ".join(fulfill_parts))
            fulfill_lbl.setObjectName("mutedText")
            fulfill_lbl.setWordWrap(True)
            layout.addWidget(fulfill_lbl)

            if fulfillment == "delivery" and order.get("delivery_address"):
                addr_str = order["delivery_address"]
                if order.get("delivery_phone"):
                    addr_str += f" · {order['delivery_phone']}"
                addr_lbl = QLabel(f"📍 {addr_str}")
                addr_lbl.setObjectName("mutedText")
                addr_lbl.setWordWrap(True)
                layout.addWidget(addr_lbl)

            delivery_fee = to_decimal(order.get("delivery_fee", "0"))
            fee_note = (
                f" · {t('confirm_delivery_fee', fee=format_money(delivery_fee, currency))}"
                if delivery_fee > Decimal("0")
                else ""
            )
            meta = QLabel(
                f"{format_datetime(order['created_at'])} · "
                f"{t('checkout_total')} {format_money(order['total_amount'], currency)}{fee_note}"
            )
            meta.setStyleSheet("font-weight: 600;")
            layout.addWidget(meta)

            for item in order.get("items", []):
                line = QLabel(
                    f"• {item.get('product_name', '')} · "
                    f"{format_quantity(item['quantity'])} {unit_label(item.get('unit', 'piece'))} × "
                    f"{format_money(item['unit_price'], currency)} = "
                    f"{format_money(item['line_total'], currency)}"
                )
                line.setWordWrap(True)
                layout.addWidget(line)

            actions_row = QHBoxLayout()
            actions_row.setSpacing(8)
            pdf_btn = QPushButton("📄 PDF чек")
            pdf_btn.clicked.connect(lambda _=False, o=order, c=code: self._export_order_pdf(o, c))
            email_btn = QPushButton("✉️ Email-ге жіберу")
            email_btn.clicked.connect(lambda _=False, oid=order_id, c=code: self._email_order_receipt(oid, c))
            actions_row.addWidget(pdf_btn)
            actions_row.addWidget(email_btn)

            if status == "reserved":
                cancel_btn = QPushButton(t("orders_cancel_btn"))
                cancel_btn.setProperty("variant", "danger")
                cancel_btn.setDisabled(order_id in self.cancelling_ids)
                cancel_btn.clicked.connect(
                    lambda _=False, oid=order_id, c=code: self._cancel_order(oid, c)
                )
                actions_row.addWidget(cancel_btn)
            actions_row.addStretch(1)
            layout.addLayout(actions_row)

            self.orders_container.addWidget(card)

    def _export_orders_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "CSV сақтау", "obalai_my_orders.csv", "CSV Files (*.csv)")
        if not path:
            return
        try:
            data = self.api.download_bytes("/api/export/orders.csv")
            Path(path).write_bytes(data)
            self.action_feedback.set_message(f"Тапсырыстар CSV файлына сақталды: {Path(path).name}", "success")
        except (ApiError, OSError) as exc:
            self.action_feedback.set_message(str(exc), "error")

    def _export_order_pdf(self, order: dict[str, Any], code: str) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "PDF чек сақтау", f"obalai_{code}.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            export_order_receipt_pdf_unicode(order, path)
            self.action_feedback.set_message(f"PDF чек сақталды: {Path(path).name}", "success")
        except OSError as exc:
            self.action_feedback.set_message(str(exc), "error")

    def _email_order_receipt(self, order_id: str, code: str) -> None:
        try:
            res = self.api.send_order_receipt_email(order_id)
            self.action_feedback.set_message(
                f"{code} чегі {res.get('recipient_email')} поштасына жіберілді ({res.get('delivery_mode')}).",
                "success",
            )
        except ApiError as exc:
            self.action_feedback.set_message(translate_api_error(exc), "error")

    def _cancel_order(self, order_id: str, code: str) -> None:
        if order_id in self.cancelling_ids:
            return
        reply = QMessageBox.question(
            self,
            t("orders_cancel_confirm_title"),
            t("orders_cancel_confirm_body", code=code),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.cancelling_ids.add(order_id)
        self.action_feedback.clear()
        self._render_orders()
        try:
            res = self.api.cancel_buyer_order(order_id)
        except ApiError as exc:
            self.cancelling_ids.discard(order_id)
            self.action_feedback.set_message(translate_api_error(exc), "error")
            self._render_orders()
            return

        self.cancelling_ids.discard(order_id)
        for o in self.orders:
            if str(o["id"]) == order_id:
                o["status"] = res.get("status", "cancelled")
                o["payment_status"] = res.get("payment_status", o.get("payment_status"))
                break
        self._render_orders()
        self.action_feedback.set_message(t("orders_cancelled_ok", code=code), "success")
