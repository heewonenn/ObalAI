from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .charts_widget import AnalyticsDashboardPanel
from .formatting import (
    batch_status_label,
    format_datetime,
    format_money,
    format_quantity,
    fulfillment_label,
    order_status_label,
    payment_method_label,
    payment_status_label,
    role_label,
    store_type_label,
)
from .i18n import t
from .widgets import FeedbackBanner, SiteFooter, repolish


class AdminView(QWidget):
    """Admin Panel: KPI stats + Users (Ban/Unban), Stores (Activate/Deactivate), Batches (Delete), Orders."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_back_to_catalog: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_back_to_catalog = on_back_to_catalog

        self.stats: dict[str, Any] | None = None
        self.users: list[dict[str, Any]] = []
        self.stores: list[dict[str, Any]] = []
        self.batches: list[dict[str, Any]] = []
        self.orders: list[dict[str, Any]] = []
        self.email_logs: list[dict[str, Any]] = []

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
        root.setSpacing(16)

        top_bar = QHBoxLayout()
        self.back_btn: QPushButton | None = None
        if self.on_back_to_catalog is not None:
            self.back_btn = QPushButton(t("back_to_catalog"))
            self.back_btn.setProperty("variant", "link")
            self.back_btn.clicked.connect(self.on_back_to_catalog)
            top_bar.addWidget(self.back_btn)
        top_bar.addStretch(1)
        self.refresh_btn = QPushButton(t("refresh"))
        self.refresh_btn.clicked.connect(self.refresh)
        top_bar.addWidget(self.refresh_btn)
        root.addLayout(top_bar)

        self.heading = QLabel(t("admin_title"))
        self.heading.setObjectName("pageTitle")
        self.subtitle = QLabel(t("admin_subtitle"))
        self.subtitle.setObjectName("mutedText")
        self.subtitle.setWordWrap(True)
        root.addWidget(self.heading)
        root.addWidget(self.subtitle)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        # KPI Cards Row
        self.kpi_container = QWidget()
        kpi_row = QHBoxLayout(self.kpi_container)
        kpi_row.setContentsMargins(0, 0, 0, 0)
        kpi_row.setSpacing(12)

        self.kpi_users_title = QLabel(t("admin_kpi_users"))
        self.kpi_users_val = QLabel("0")
        self.kpi_users_sub = QLabel()
        self.kpi_stores_title = QLabel(t("admin_kpi_stores"))
        self.kpi_stores_val = QLabel("0")
        self.kpi_stores_sub = QLabel()
        self.kpi_batches_title = QLabel(t("admin_kpi_batches"))
        self.kpi_batches_val = QLabel("0")
        self.kpi_batches_sub = QLabel()
        self.kpi_orders_title = QLabel(t("admin_kpi_orders"))
        self.kpi_orders_val = QLabel("0")
        self.kpi_orders_sub = QLabel()

        kpi_row.addWidget(self._build_kpi_card(self.kpi_users_title, self.kpi_users_val, self.kpi_users_sub), stretch=1)
        kpi_row.addWidget(self._build_kpi_card(self.kpi_stores_title, self.kpi_stores_val, self.kpi_stores_sub), stretch=1)
        kpi_row.addWidget(self._build_kpi_card(self.kpi_batches_title, self.kpi_batches_val, self.kpi_batches_sub), stretch=1)
        kpi_row.addWidget(self._build_kpi_card(self.kpi_orders_title, self.kpi_orders_val, self.kpi_orders_sub), stretch=1)
        root.addWidget(self.kpi_container)

        # Tabs
        self.tabs = QTabWidget()

        self.users_tab = QWidget()
        self.users_layout = QVBoxLayout(self.users_tab)
        self.users_layout.setSpacing(8)
        self.users_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.stores_tab = QWidget()
        self.stores_layout = QVBoxLayout(self.stores_tab)
        self.stores_layout.setSpacing(8)
        self.stores_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.batches_tab = QWidget()
        self.batches_layout = QVBoxLayout(self.batches_tab)
        self.batches_layout.setSpacing(8)
        self.batches_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.orders_tab = QWidget()
        self.orders_layout = QVBoxLayout(self.orders_tab)
        self.orders_layout.setSpacing(8)
        self.orders_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.charts_panel = AnalyticsDashboardPanel(self.api, scope="platform")

        self.email_logs_tab = QWidget()
        self.email_logs_layout = QVBoxLayout(self.email_logs_tab)
        self.email_logs_layout.setSpacing(8)
        self.email_logs_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.tabs.addTab(self.users_tab, t("admin_tab_users"))
        self.tabs.addTab(self.stores_tab, t("admin_tab_stores"))
        self.tabs.addTab(self.batches_tab, t("admin_tab_batches"))
        self.tabs.addTab(self.orders_tab, t("admin_tab_orders"))
        self.tabs.addTab(self.charts_panel, "📊 Графиктер және Экспорт")
        self.tabs.addTab(self.email_logs_tab, "✉️ Пошта журналы")
        root.addWidget(self.tabs)

        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        page_wrap.addStretch(1)
        page_wrap.addWidget(content, stretch=100)
        page_wrap.addStretch(1)
        scroll.setWidget(page)
        outer.addWidget(scroll)

    def _build_kpi_card(self, title_lbl: QLabel, val_lbl: QLabel, sub_lbl: QLabel) -> QFrame:
        card = QFrame()
        card.setObjectName("kpiCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(4)
        title_lbl.setObjectName("kpiLabel")
        val_lbl.setObjectName("kpiValue")
        sub_lbl.setObjectName("mutedText")
        sub_lbl.setWordWrap(True)
        cl.addWidget(title_lbl)
        cl.addWidget(val_lbl)
        cl.addWidget(sub_lbl)
        return card

    def _clear_box(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def reset_state(self) -> None:
        self.stats = None
        self.users = []
        self.stores = []
        self.batches = []
        self.orders = []
        self.email_logs = []
        self.feedback.clear()
        self._clear_box(self.users_layout)
        self._clear_box(self.stores_layout)
        self._clear_box(self.batches_layout)
        self._clear_box(self.orders_layout)
        self._clear_box(self.email_logs_layout)

    def retranslate_ui(self) -> None:
        if self.back_btn is not None:
            self.back_btn.setText(t("back_to_catalog"))
        self.refresh_btn.setText(t("refresh"))
        self.heading.setText(t("admin_title"))
        self.subtitle.setText(t("admin_subtitle"))
        self.kpi_users_title.setText(t("admin_kpi_users"))
        self.kpi_stores_title.setText(t("admin_kpi_stores"))
        self.kpi_batches_title.setText(t("admin_kpi_batches"))
        self.kpi_orders_title.setText(t("admin_kpi_orders"))
        self.tabs.setTabText(0, t("admin_tab_users"))
        self.tabs.setTabText(1, t("admin_tab_stores"))
        self.tabs.setTabText(2, t("admin_tab_batches"))
        self.tabs.setTabText(3, t("admin_tab_orders"))
        self.footer.retranslate_ui()
        if self.stats:
            self._render_stats()
            self._render_users()
            self._render_stores()
            self._render_batches()
            self._render_orders()

    def refresh(self) -> None:
        user = self.api.user
        is_admin = bool(user and user.get("role") == "admin" and self.api.token)
        self.kpi_container.setVisible(is_admin)
        self.tabs.setVisible(is_admin)
        if not is_admin:
            self.feedback.set_message(t("admin_no_access"), "error")
            return

        self.refresh_btn.setDisabled(True)
        self.feedback.set_message(t("loading"), "")
        try:
            self.stats = self.api.get_admin_stats()
            self.users = self.api.list_admin_users()
            self.stores = self.api.list_admin_stores()
            self.batches = self.api.list_admin_batches()
            self.orders = self.api.list_admin_orders()
            self.email_logs = self.api.list_email_logs(limit=40)
        except ApiError as exc:
            self.refresh_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return

        self.refresh_btn.setDisabled(False)
        self.charts_panel.refresh()
        self._render_email_logs()
        self.feedback.clear()
        self._render_stats()
        self._render_users()
        self._render_stores()
        self._render_batches()
        self._render_orders()

    def _render_stats(self) -> None:
        if not self.stats:
            return
        s = self.stats
        self.kpi_users_val.setText(str(s.get("total_users", 0)))
        self.kpi_users_sub.setText(
            f"{t('admin_active')}: {s.get('active_users', 0)} · "
            f"{t('role_buyer')}: {s.get('total_buyers', 0)} · {t('role_seller')}: {s.get('total_sellers', 0)}"
        )
        self.kpi_stores_val.setText(f"{s.get('active_stores', 0)} / {s.get('total_stores', 0)}")
        by_type = s.get("stores_by_type") or {}
        type_parts = [f"{store_type_label(k)}: {v}" for k, v in by_type.items()]
        self.kpi_stores_sub.setText(" · ".join(type_parts[:4]))

        self.kpi_batches_val.setText(str(s.get("active_batches", 0)))
        self.kpi_batches_sub.setText(f"{t('checkout_savings')} {format_money(s.get('total_estimated_savings_kzt', 0))}")

        self.kpi_orders_val.setText(str(s.get("total_orders", 0)))
        self.kpi_orders_sub.setText(f"GMV: {format_money(s.get('total_gmv_kzt', 0))}")

    def _render_users(self) -> None:
        self._clear_box(self.users_layout)
        current_id = str(self.api.user["id"]) if self.api.user else ""
        for u in self.users:
            uid = str(u["id"])
            card = QFrame()
            card.setObjectName("orderCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            row.setSpacing(12)

            info = QVBoxLayout()
            info.setSpacing(2)
            name_str = u.get("full_name") or u["email"]
            title = QLabel(f"{name_str} ({u['email']})")
            title.setStyleSheet("font-weight: 700;")
            meta = QLabel(
                f"{role_label(u['role'])} · {u.get('phone') or '—'} · {format_datetime(u['created_at'])}"
            )
            meta.setObjectName("mutedText")
            info.addWidget(title)
            info.addWidget(meta)
            row.addLayout(info, stretch=1)

            active = bool(u.get("is_active", True))
            pill = QLabel(t("admin_active") if active else t("admin_inactive"))
            pill.setObjectName("statusPill")
            pill.setProperty("batchStatus", "active" if active else "expired")
            repolish(pill)
            row.addWidget(pill)

            btn = QPushButton(t("admin_ban") if active else t("admin_unban"))
            if active:
                btn.setProperty("variant", "danger")
            else:
                btn.setProperty("variant", "primary")
            btn.setDisabled(uid == current_id)
            btn.clicked.connect(
                lambda _=False, user_id=uid, new_state=not active, email=u["email"]: self._toggle_user(
                    user_id, new_state, email
                )
            )
            row.addWidget(btn)
            self.users_layout.addWidget(card)

    def _toggle_user(self, user_id: str, new_active: bool, email: str) -> None:
        try:
            self.api.set_admin_user_status(user_id, new_active)
        except ApiError as exc:
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.refresh()
        self.feedback.set_message(t("admin_user_updated", email=email), "success")

    def _render_stores(self) -> None:
        self._clear_box(self.stores_layout)
        for st in self.stores:
            sid = str(st["id"])
            card = QFrame()
            card.setObjectName("orderCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            row.setSpacing(12)

            info = QVBoxLayout()
            info.setSpacing(2)
            head = QHBoxLayout()
            head.setSpacing(8)
            title = QLabel(st["name"])
            title.setStyleSheet("font-weight: 700;")
            v_badge = QLabel(store_type_label(st.get("store_type")))
            v_badge.setObjectName("venueBadge")
            head.addWidget(title)
            head.addWidget(v_badge)
            head.addStretch(1)
            info.addLayout(head)

            meta = QLabel(
                f"{st['city']}, {st['address']} · {st.get('owner_email', '')} · "
                f"{t('admin_kpi_batches')}: {st.get('active_batches_count', 0)}"
            )
            meta.setObjectName("mutedText")
            meta.setWordWrap(True)
            info.addWidget(meta)
            row.addLayout(info, stretch=1)

            active = bool(st.get("is_active", True))
            pill = QLabel(t("admin_active") if active else t("admin_inactive"))
            pill.setObjectName("statusPill")
            pill.setProperty("batchStatus", "active" if active else "expired")
            repolish(pill)
            row.addWidget(pill)

            btn = QPushButton(t("admin_deactivate") if active else t("admin_activate"))
            if active:
                btn.setProperty("variant", "danger")
            else:
                btn.setProperty("variant", "primary")
            btn.clicked.connect(
                lambda _=False, store_id=sid, new_state=not active, name=st["name"]: self._toggle_store(
                    store_id, new_state, name
                )
            )
            row.addWidget(btn)
            self.stores_layout.addWidget(card)

    def _toggle_store(self, store_id: str, new_active: bool, name: str) -> None:
        try:
            self.api.set_admin_store_status(store_id, new_active)
        except ApiError as exc:
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.refresh()
        self.feedback.set_message(t("admin_store_updated", name=name), "success")

    def _render_batches(self) -> None:
        self._clear_box(self.batches_layout)
        for b in self.batches:
            bid = str(b["batch_id"])
            card = QFrame()
            card.setObjectName("orderCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            row.setSpacing(12)

            info = QVBoxLayout()
            info.setSpacing(2)
            title = QLabel(f"{b['product_name']} — {b['store_name']} ({store_type_label(b.get('store_type'))})")
            title.setStyleSheet("font-weight: 700;")
            title.setWordWrap(True)
            meta = QLabel(
                f"{b['city']} · {format_money(b['discount_price'])} / {format_money(b['regular_price'])} · "
                f"{format_quantity(b['quantity_available'])} · {format_datetime(b['expires_at'])}"
            )
            meta.setObjectName("mutedText")
            meta.setWordWrap(True)
            info.addWidget(title)
            info.addWidget(meta)
            row.addLayout(info, stretch=1)

            pill = QLabel(batch_status_label(b["status"]))
            pill.setObjectName("statusPill")
            pill.setProperty("batchStatus", b["status"])
            repolish(pill)
            row.addWidget(pill)

            del_btn = QPushButton(t("admin_remove_batch"))
            del_btn.setProperty("variant", "danger")
            del_btn.clicked.connect(
                lambda _=False, batch_id=bid, pname=b["product_name"]: self._remove_batch(batch_id, pname)
            )
            row.addWidget(del_btn)
            self.batches_layout.addWidget(card)

    def _remove_batch(self, batch_id: str, product_name: str) -> None:
        ans = QMessageBox.question(
            self,
            t("admin_remove_batch"),
            t("admin_confirm_remove_batch", name=product_name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        try:
            self.api.delete_admin_batch(batch_id)
        except ApiError as exc:
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.refresh()
        self.feedback.set_message(t("admin_batch_removed"), "success")

    def _render_orders(self) -> None:
        self._clear_box(self.orders_layout)
        for o in self.orders:
            oid = str(o["id"])
            card = QFrame()
            card.setObjectName("orderCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            row.setSpacing(12)

            info = QVBoxLayout()
            info.setSpacing(2)
            title = QLabel(f"OB-{oid[:8].upper()} · {o['store_name']} ← {o['buyer_email']}")
            title.setStyleSheet("font-weight: 700;")
            title.setWordWrap(True)
            meta = QLabel(
                f"{format_datetime(o['created_at'])} · {fulfillment_label(o.get('fulfillment_method'))} · "
                f"{payment_method_label(o.get('payment_method'))} · "
                f"{format_money(o['total_amount'])}"
            )
            meta.setObjectName("mutedText")
            meta.setWordWrap(True)
            info.addWidget(title)
            info.addWidget(meta)
            row.addLayout(info, stretch=1)

            pay_pill = QLabel(payment_status_label(o.get("payment_status")))
            pay_pill.setObjectName("paymentPill")
            pay_pill.setProperty("payStatus", o.get("payment_status", "unpaid"))
            repolish(pay_pill)
            row.addWidget(pay_pill)

            st_pill = QLabel(order_status_label(o["status"]))
            st_pill.setObjectName("statusPill")
            st_pill.setProperty("orderStatus", o["status"])
            repolish(st_pill)
            row.addWidget(st_pill)

            self.orders_layout.addWidget(card)

    def _render_email_logs(self) -> None:
        self._clear_box(self.email_logs_layout)
        if not self.email_logs:
            lbl = QLabel("Пошта журналы бос.")
            lbl.setObjectName("mutedText")
            self.email_logs_layout.addWidget(lbl)
            return
        for row in self.email_logs:
            card = QFrame()
            card.setObjectName("orderCard")
            hl = QHBoxLayout(card)
            hl.setContentsMargins(14, 10, 14, 10)
            hl.setSpacing(12)
            col = QVBoxLayout()
            col.setSpacing(2)
            title = QLabel(f"✉️ {row.get('subject', '')} → {row.get('recipient_email', '')}")
            title.setStyleSheet("font-weight: 700;")
            title.setWordWrap(True)
            meta = QLabel(
                f"{format_datetime(row['created_at'])} · Түрі: {row.get('email_type')} · "
                f"Режим: {row.get('delivery_mode')} · Күйі: {row.get('status')}"
                + (f" · {row['outbox_file']}" if row.get("outbox_file") else "")
            )
            meta.setObjectName("mutedText")
            meta.setWordWrap(True)
            col.addWidget(title)
            col.addWidget(meta)
            hl.addLayout(col, stretch=1)
            self.email_logs_layout.addWidget(card)
