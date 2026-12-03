from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QDateTime, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .formatting import (
    batch_status_label,
    format_datetime,
    format_decimal_api,
    format_money,
    format_quantity,
    fulfillment_label,
    order_status_label,
    payment_method_label,
    payment_status_label,
    risk_level_label,
    store_type_label,
    to_decimal,
    unit_label,
)
from .i18n import get_lang, store_type_options, t, unit_options
from .widgets import FeedbackBanner, FormSymbol, RemoteImageWidget, SiteFooter, repolish


ORDERS_PAGE_SIZE = 50


class EditBatchDialog(QDialog):
    """Modal dialog to edit an existing seller batch (including photo upload and category)."""

    def __init__(
        self,
        api: ObalApiClient,
        batch: dict[str, Any],
        categories: list[dict[str, Any]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.batch = batch
        self.batch_id = str(batch["batch_id"])
        self.updated_batch: dict[str, Any] | None = None
        product = batch.get("product", {})
        self.uploaded_image_url: str | None = product.get("image_url")

        self.setWindowTitle(t("seller_edit_batch_title"))
        self.setModal(True)
        self.setMinimumWidth(500)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(10)

        title = QLabel(t("seller_edit_batch_title"))
        title.setObjectName("dialogTitle")
        root.addWidget(title)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        root.addWidget(QLabel(t("seller_prod_name")))
        self.name_input = QLineEdit(product.get("name", ""))
        self.name_input.setMaxLength(180)
        root.addWidget(self.name_input)

        row_meta = QHBoxLayout()
        u_col = QVBoxLayout()
        u_col.addWidget(QLabel(t("seller_prod_unit")))
        self.unit_combo = QComboBox()
        for val, lbl in unit_options():
            self.unit_combo.addItem(lbl, val)
        uidx = self.unit_combo.findData(product.get("unit", "piece"))
        if uidx >= 0:
            self.unit_combo.setCurrentIndex(uidx)
        u_col.addWidget(self.unit_combo)

        c_col = QVBoxLayout()
        c_col.addWidget(QLabel(t("seller_prod_category")))
        self.cat_combo = QComboBox()
        self.cat_combo.addItem("—", None)
        for cat in categories:
            self.cat_combo.addItem(cat["name"], cat["slug"])
        cidx = self.cat_combo.findData(product.get("category_slug"))
        if cidx >= 0:
            self.cat_combo.setCurrentIndex(cidx)
        c_col.addWidget(self.cat_combo)
        row_meta.addLayout(u_col, stretch=1)
        row_meta.addLayout(c_col, stretch=1)
        root.addLayout(row_meta)

        root.addWidget(QLabel(t("seller_prod_desc")))
        self.desc_input = QPlainTextEdit(product.get("description") or "")
        self.desc_input.setMaximumHeight(64)
        root.addWidget(self.desc_input)

        row_nums = QHBoxLayout()
        q_col = QVBoxLayout()
        q_col.addWidget(QLabel(t("seller_qty")))
        self.qty_input = QDoubleSpinBox()
        self.qty_input.setDecimals(3)
        self.qty_input.setRange(0.0, 999_999_999.999)
        self.qty_input.setValue(float(to_decimal(batch["quantity_available"])))
        q_col.addWidget(self.qty_input)

        r_col = QVBoxLayout()
        r_col.addWidget(QLabel(t("seller_reg_price")))
        self.reg_input = QDoubleSpinBox()
        self.reg_input.setDecimals(2)
        self.reg_input.setRange(0.0, 9_999_999_999.99)
        self.reg_input.setValue(float(to_decimal(batch["regular_price"])))
        r_col.addWidget(self.reg_input)

        d_col = QVBoxLayout()
        d_col.addWidget(QLabel(t("seller_disc_price")))
        self.disc_input = QDoubleSpinBox()
        self.disc_input.setDecimals(2)
        self.disc_input.setRange(0.0, 9_999_999_999.99)
        self.disc_input.setValue(float(to_decimal(batch["discount_price"])))
        d_col.addWidget(self.disc_input)
        row_nums.addLayout(q_col)
        row_nums.addLayout(r_col)
        row_nums.addLayout(d_col)
        root.addLayout(row_nums)

        root.addWidget(QLabel(t("seller_expires_at")))
        self.expires_input = QDateTimeEdit()
        self.expires_input.setCalendarPopup(True)
        self.expires_input.setDisplayFormat("dd.MM.yyyy HH:mm")
        try:
            dt = datetime.fromisoformat(batch["expires_at"].replace("Z", "+00:00")).astimezone()
        except ValueError:
            dt = datetime.now() + timedelta(hours=24)
        self.expires_input.setDateTime(QDateTime(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0))
        root.addWidget(self.expires_input)

        # Photo row
        photo_row = QHBoxLayout()
        self.photo_preview = RemoteImageWidget(self.api, self.uploaded_image_url, height=58, radius=8.0)
        self.photo_preview.setFixedWidth(84)
        photo_row.addWidget(self.photo_preview)

        self.photo_label = QLabel(
            t("seller_photo_uploaded", url=self.uploaded_image_url)
            if self.uploaded_image_url
            else t("seller_photo_none")
        )
        self.photo_label.setObjectName("mutedText")
        self.photo_label.setWordWrap(True)
        photo_row.addWidget(self.photo_label, stretch=1)

        self.upload_btn = QPushButton(t("seller_upload_photo"))
        self.upload_btn.clicked.connect(self._upload_photo)
        photo_row.addWidget(self.upload_btn)
        root.addLayout(photo_row)

        btns = QHBoxLayout()
        self.save_btn = QPushButton(t("save"))
        self.save_btn.setProperty("variant", "primary")
        self.save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton(t("cancel"))
        cancel_btn.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(cancel_btn)
        btns.addWidget(self.save_btn)
        root.addLayout(btns)

    def _upload_photo(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t("seller_upload_photo"),
            "",
            "Images (*.jpg *.jpeg *.png *.webp)",
        )
        if not file_path:
            return
        self.upload_btn.setDisabled(True)
        try:
            res = self.api.upload_image(file_path)
        except ApiError as exc:
            self.upload_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.upload_btn.setDisabled(False)
        self.uploaded_image_url = res["image_url"]
        self.photo_label.setText(t("seller_photo_uploaded", url=self.uploaded_image_url))
        self.photo_preview.set_image_url(self.uploaded_image_url, api=self.api)

    def _save(self) -> None:
        name = self.name_input.text().strip()
        if not name:
            self.feedback.set_message(t("seller_err_name"), "error")
            return
        reg = Decimal(f"{self.reg_input.value():.2f}")
        disc = Decimal(f"{self.disc_input.value():.2f}")
        if disc > reg:
            self.feedback.set_message(t("seller_err_price"), "error")
            return
        local_dt = self.expires_input.dateTime().toPython().astimezone()
        if local_dt <= datetime.now(timezone.utc):
            self.feedback.set_message(t("seller_err_expiry"), "error")
            return

        self.save_btn.setDisabled(True)
        try:
            updated = self.api.update_seller_batch(
                self.batch_id,
                name=name,
                description=self.desc_input.toPlainText().strip(),
                unit=self.unit_combo.currentData(),
                category_slug=self.cat_combo.currentData(),
                quantity_available=format_decimal_api(Decimal(f"{self.qty_input.value():.3f}"), places=3),
                regular_price=format_decimal_api(reg, places=2),
                discount_price=format_decimal_api(disc, places=2),
                expires_at_iso=local_dt.astimezone(timezone.utc).isoformat(),
                image_url=self.uploaded_image_url,
            )
        except ApiError as exc:
            self.save_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.updated_batch = updated
        self.save_btn.setDisabled(False)
        self.accept()


class SellerView(QWidget):
    """Seller dashboard: store setup/edit, photo batch publishing, Seller AI Insights, batches & orders."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_request_auth: Callable[[str, str], None],
        on_view_published: Callable[[str], None],
        on_back_to_catalog: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_request_auth = on_request_auth
        self.on_view_published = on_view_published
        self.on_back_to_catalog = on_back_to_catalog

        self.store: dict[str, Any] | None = None
        self.editing_store = False
        self.categories: list[dict[str, Any]] = []
        self.uploaded_image_url: str | None = None
        self.published_product_name: str | None = None
        self.batches: list[dict[str, Any]] = []
        self.updating_batch_ids: set[str] = set()
        self.orders: list[dict[str, Any]] = []
        self.orders_offset = 0
        self.orders_has_more = False
        self.transitioning_order_ids: set[str] = set()
        self.last_insights: dict[str, Any] | None = None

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
        self.root = QVBoxLayout(content)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(18)

        self.back_btn: QPushButton | None = None
        if self.on_back_to_catalog is not None:
            self.back_btn = QPushButton(t("back_to_catalog"))
            self.back_btn.setProperty("variant", "link")
            self.back_btn.clicked.connect(self.on_back_to_catalog)
            self.root.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.heading = QLabel(t("seller_title"))
        self.heading.setObjectName("pageTitle")
        self.subtitle = QLabel(t("seller_subtitle"))
        self.subtitle.setObjectName("mutedText")
        self.subtitle.setWordWrap(True)
        self.root.addWidget(self.heading)
        self.root.addWidget(self.subtitle)

        # Gate panel for guests or buyers
        self.gate_card = QFrame()
        self.gate_card.setObjectName("surfaceCard")
        self.gate_card.setMaximumWidth(700)
        gate_layout = QVBoxLayout(self.gate_card)
        gate_layout.setContentsMargins(26, 24, 26, 24)
        gate_layout.setSpacing(12)
        gate_layout.addWidget(FormSymbol("↗"))
        self.gate_title = QLabel(t("seller_gate_title"))
        self.gate_title.setObjectName("sectionTitle")
        self.gate_message = QLabel(t("seller_gate_guest"))
        self.gate_message.setObjectName("mutedText")
        self.gate_message.setWordWrap(True)
        gate_buttons = QHBoxLayout()
        self.gate_login_btn = QPushButton(t("auth_submit_login"))
        self.gate_login_btn.setProperty("variant", "primary")
        self.gate_login_btn.clicked.connect(lambda: self.on_request_auth("login", "seller"))
        self.gate_register_btn = QPushButton(t("seller_gate_register"))
        self.gate_register_btn.clicked.connect(lambda: self.on_request_auth("register", "seller"))
        gate_buttons.addWidget(self.gate_login_btn)
        gate_buttons.addWidget(self.gate_register_btn)
        gate_buttons.addStretch(1)
        gate_layout.addWidget(self.gate_title)
        gate_layout.addWidget(self.gate_message)
        gate_layout.addLayout(gate_buttons)
        self.root.addWidget(self.gate_card)

        # Workspace for authenticated sellers
        self.workspace = QWidget()
        ws_layout = QVBoxLayout(self.workspace)
        ws_layout.setContentsMargins(0, 0, 0, 0)
        ws_layout.setSpacing(16)

        top_panels = QHBoxLayout()
        top_panels.setSpacing(16)

        # 01 / Store panel
        store_card = QFrame()
        store_card.setObjectName("surfaceCard")
        store_layout = QVBoxLayout(store_card)
        store_layout.setContentsMargins(20, 18, 20, 18)
        store_layout.setSpacing(10)

        self.step1_lbl = QLabel(t("seller_step_store"))
        self.step1_lbl.setObjectName("stepLabel")
        self.store_heading = QLabel(t("seller_store_heading"))
        self.store_heading.setObjectName("sectionTitle")
        self.store_feedback = FeedbackBanner()
        store_layout.addWidget(self.step1_lbl)
        store_layout.addWidget(self.store_heading)
        store_layout.addWidget(self.store_feedback)

        self.store_details = QFrame()
        self.store_details.setObjectName("storeSummary")
        details_layout = QVBoxLayout(self.store_details)
        details_layout.setContentsMargins(16, 16, 16, 16)
        details_layout.setSpacing(6)
        details_head = QHBoxLayout()
        details_head.addWidget(FormSymbol("⌂"))
        self.store_type_badge = QLabel()
        self.store_type_badge.setObjectName("venueBadge")
        details_head.addWidget(self.store_type_badge)
        details_head.addStretch(1)
        details_layout.addLayout(details_head)

        self.store_name_label = QLabel()
        self.store_name_label.setObjectName("productTitle")
        self.store_name_label.setWordWrap(True)
        self.store_location_label = QLabel()
        self.store_location_label.setObjectName("mutedText")
        self.store_location_label.setWordWrap(True)
        self.store_extra_label = QLabel()
        self.store_extra_label.setObjectName("mutedText")
        self.store_extra_label.setWordWrap(True)
        details_layout.addWidget(self.store_name_label)
        details_layout.addWidget(self.store_location_label)
        details_layout.addWidget(self.store_extra_label)

        self.edit_store_btn = QPushButton(t("seller_store_edit_btn"))
        self.edit_store_btn.clicked.connect(self._enter_store_edit)
        details_layout.addWidget(self.edit_store_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        self.store_details.setVisible(False)
        store_layout.addWidget(self.store_details)

        self.store_form = QWidget()
        sf_layout = QVBoxLayout(self.store_form)
        sf_layout.setContentsMargins(0, 0, 0, 0)
        sf_layout.setSpacing(7)

        self.lbl_st_name = QLabel(t("seller_store_name"))
        self.store_name_input = QLineEdit()
        self.store_name_input.setMaxLength(160)
        sf_layout.addWidget(self.lbl_st_name)
        sf_layout.addWidget(self.store_name_input)

        self.lbl_st_type = QLabel(t("seller_store_type"))
        self.store_type_combo = QComboBox()
        self._populate_store_type_combo()
        sf_layout.addWidget(self.lbl_st_type)
        sf_layout.addWidget(self.store_type_combo)

        self.lbl_st_city = QLabel(t("seller_store_city"))
        self.store_city_input = QLineEdit()
        self.store_city_input.setMaxLength(120)
        sf_layout.addWidget(self.lbl_st_city)
        sf_layout.addWidget(self.store_city_input)

        self.lbl_st_addr = QLabel(t("seller_store_address"))
        self.store_address_input = QLineEdit()
        self.store_address_input.setMaxLength(500)
        sf_layout.addWidget(self.lbl_st_addr)
        sf_layout.addWidget(self.store_address_input)

        self.lbl_st_phone = QLabel(t("seller_store_phone"))
        self.store_phone_input = QLineEdit()
        self.store_phone_input.setMaxLength(32)
        self.store_phone_input.setPlaceholderText("+7 700 123 45 67")
        sf_layout.addWidget(self.lbl_st_phone)
        sf_layout.addWidget(self.store_phone_input)

        self.lbl_st_hours = QLabel(t("seller_store_hours"))
        self.store_hours_input = QLineEdit()
        self.store_hours_input.setMaxLength(120)
        self.store_hours_input.setPlaceholderText("09:00–22:00")
        sf_layout.addWidget(self.lbl_st_hours)
        sf_layout.addWidget(self.store_hours_input)

        self.lbl_st_desc = QLabel(t("seller_store_desc"))
        self.store_desc_input = QPlainTextEdit()
        self.store_desc_input.setMaximumHeight(54)
        sf_layout.addWidget(self.lbl_st_desc)
        sf_layout.addWidget(self.store_desc_input)

        store_btn_row = QHBoxLayout()
        self.store_submit_btn = QPushButton(t("seller_store_save"))
        self.store_submit_btn.setProperty("variant", "primary")
        self.store_submit_btn.clicked.connect(self._submit_store)
        self.store_cancel_edit_btn = QPushButton(t("seller_store_cancel_edit"))
        self.store_cancel_edit_btn.setVisible(False)
        self.store_cancel_edit_btn.clicked.connect(self._cancel_store_edit)
        store_btn_row.addWidget(self.store_submit_btn)
        store_btn_row.addWidget(self.store_cancel_edit_btn)
        store_btn_row.addStretch(1)
        sf_layout.addLayout(store_btn_row)
        self.store_form.setVisible(False)
        store_layout.addWidget(self.store_form)
        store_layout.addStretch(1)

        # 02 / Batch publish panel
        batch_card = QFrame()
        batch_card.setObjectName("surfaceCard")
        batch_layout = QVBoxLayout(batch_card)
        batch_layout.setContentsMargins(20, 18, 20, 18)
        batch_layout.setSpacing(10)

        self.step2_lbl = QLabel(t("seller_step_batch"))
        self.step2_lbl.setObjectName("stepLabel")
        self.batch_heading = QLabel(t("seller_batch_heading"))
        self.batch_heading.setObjectName("sectionTitle")
        self.batch_placeholder = QLabel(t("seller_batch_placeholder"))
        self.batch_placeholder.setObjectName("mutedText")
        self.batch_placeholder.setWordWrap(True)
        batch_layout.addWidget(self.step2_lbl)
        batch_layout.addWidget(self.batch_heading)
        batch_layout.addWidget(self.batch_placeholder)

        self.batch_form = QWidget()
        bf_layout = QVBoxLayout(self.batch_form)
        bf_layout.setContentsMargins(0, 0, 0, 0)
        bf_layout.setSpacing(8)

        row_name = QHBoxLayout()
        name_col = QVBoxLayout()
        self.lbl_prod_name = QLabel(t("seller_prod_name"))
        self.product_name_input = QLineEdit()
        self.product_name_input.setMaxLength(180)
        self.product_name_input.setPlaceholderText(t("seller_prod_name_ph"))
        name_col.addWidget(self.lbl_prod_name)
        name_col.addWidget(self.product_name_input)

        unit_col = QVBoxLayout()
        self.lbl_prod_unit = QLabel(t("seller_prod_unit"))
        self.unit_combo = QComboBox()
        self._populate_unit_combo()
        unit_col.addWidget(self.lbl_prod_unit)
        unit_col.addWidget(self.unit_combo)

        cat_col = QVBoxLayout()
        self.lbl_prod_cat = QLabel(t("seller_prod_category"))
        self.category_combo = QComboBox()
        self.category_combo.addItem("—", None)
        cat_col.addWidget(self.lbl_prod_cat)
        cat_col.addWidget(self.category_combo)

        row_name.addLayout(name_col, stretch=2)
        row_name.addLayout(unit_col, stretch=1)
        row_name.addLayout(cat_col, stretch=1)
        bf_layout.addLayout(row_name)

        self.lbl_prod_desc = QLabel(t("seller_prod_desc"))
        self.product_desc_input = QPlainTextEdit()
        self.product_desc_input.setMaximumHeight(58)
        self.product_desc_input.setPlaceholderText(t("seller_prod_desc_ph"))
        bf_layout.addWidget(self.lbl_prod_desc)
        bf_layout.addWidget(self.product_desc_input)

        # Photo upload row
        self.lbl_prod_photo = QLabel(t("seller_prod_photo"))
        bf_layout.addWidget(self.lbl_prod_photo)
        photo_row = QHBoxLayout()
        photo_row.setSpacing(10)
        self.photo_preview = RemoteImageWidget(self.api, None, height=58, radius=8.0)
        self.photo_preview.setFixedWidth(84)
        photo_row.addWidget(self.photo_preview)

        self.photo_status_lbl = QLabel(t("seller_photo_none"))
        self.photo_status_lbl.setObjectName("mutedText")
        self.photo_status_lbl.setWordWrap(True)
        photo_row.addWidget(self.photo_status_lbl, stretch=1)

        self.upload_photo_btn = QPushButton(t("seller_upload_photo"))
        self.upload_photo_btn.clicked.connect(self._upload_batch_photo)
        photo_row.addWidget(self.upload_photo_btn)

        self.clear_photo_btn = QPushButton(t("seller_clear_photo"))
        self.clear_photo_btn.setProperty("variant", "link")
        self.clear_photo_btn.setVisible(False)
        self.clear_photo_btn.clicked.connect(self._clear_batch_photo)
        photo_row.addWidget(self.clear_photo_btn)
        bf_layout.addLayout(photo_row)

        row_nums = QHBoxLayout()
        qty_col = QVBoxLayout()
        self.lbl_qty = QLabel(t("seller_qty"))
        self.batch_qty_input = QDoubleSpinBox()
        self.batch_qty_input.setDecimals(3)
        self.batch_qty_input.setMinimum(0.001)
        self.batch_qty_input.setMaximum(999_999_999.999)
        self.batch_qty_input.setValue(3.0)
        qty_col.addWidget(self.lbl_qty)
        qty_col.addWidget(self.batch_qty_input)

        reg_col = QVBoxLayout()
        self.lbl_reg = QLabel(t("seller_reg_price"))
        self.regular_price_input = QDoubleSpinBox()
        self.regular_price_input.setDecimals(2)
        self.regular_price_input.setMinimum(0.0)
        self.regular_price_input.setMaximum(9_999_999_999.99)
        self.regular_price_input.setValue(1800.0)
        reg_col.addWidget(self.lbl_reg)
        reg_col.addWidget(self.regular_price_input)

        disc_col = QVBoxLayout()
        self.lbl_disc = QLabel(t("seller_disc_price"))
        self.discount_price_input = QDoubleSpinBox()
        self.discount_price_input.setDecimals(2)
        self.discount_price_input.setMinimum(0.0)
        self.discount_price_input.setMaximum(9_999_999_999.99)
        self.discount_price_input.setValue(990.0)
        disc_col.addWidget(self.lbl_disc)
        disc_col.addWidget(self.discount_price_input)

        row_nums.addLayout(qty_col)
        row_nums.addLayout(reg_col)
        row_nums.addLayout(disc_col)
        bf_layout.addLayout(row_nums)

        self.lbl_expires = QLabel(t("seller_expires_at"))
        self.expires_input = QDateTimeEdit()
        self.expires_input.setCalendarPopup(True)
        self.expires_input.setDisplayFormat("dd.MM.yyyy HH:mm")
        self._reset_default_expiry()
        bf_layout.addWidget(self.lbl_expires)
        bf_layout.addWidget(self.expires_input)

        publish_row = QHBoxLayout()
        self.publish_btn = QPushButton(t("seller_publish_btn"))
        self.publish_btn.setProperty("variant", "primary")
        self.publish_btn.clicked.connect(self._submit_batch)
        self.view_published_btn = QPushButton(t("seller_view_catalog"))
        self.view_published_btn.setProperty("variant", "link")
        self.view_published_btn.setVisible(False)
        self.view_published_btn.clicked.connect(self._open_published_in_catalog)
        publish_row.addWidget(self.publish_btn)
        publish_row.addWidget(self.view_published_btn)
        publish_row.addStretch(1)
        bf_layout.addLayout(publish_row)

        self.batch_form.setVisible(False)
        batch_layout.addWidget(self.batch_form)

        self.publish_feedback = FeedbackBanner()
        batch_layout.addWidget(self.publish_feedback)

        top_panels.addWidget(store_card, stretch=1)
        top_panels.addWidget(batch_card, stretch=2)
        ws_layout.addLayout(top_panels)

        # 03 / Seller AI Insights Panel
        ai_card = QFrame()
        ai_card.setObjectName("aiPanel")
        ai_layout = QVBoxLayout(ai_card)
        ai_layout.setContentsMargins(20, 18, 20, 18)
        ai_layout.setSpacing(10)

        ai_head = QHBoxLayout()
        ai_col = QVBoxLayout()
        ai_col.setSpacing(2)
        self.ai_step_lbl = QLabel(t("seller_ai_step"))
        self.ai_step_lbl.setObjectName("stepLabel")
        self.ai_title_lbl = QLabel(t("seller_ai_title"))
        self.ai_title_lbl.setObjectName("sectionTitle")
        self.ai_summary_lbl = QLabel()
        self.ai_summary_lbl.setObjectName("mutedText")
        self.ai_summary_lbl.setWordWrap(True)
        ai_col.addWidget(self.ai_step_lbl)
        ai_col.addWidget(self.ai_title_lbl)
        ai_col.addWidget(self.ai_summary_lbl)
        ai_head.addLayout(ai_col, stretch=1)

        self.ai_refresh_btn = QPushButton(t("refresh"))
        self.ai_refresh_btn.clicked.connect(self.load_ai_insights)
        ai_head.addWidget(self.ai_refresh_btn)
        ai_layout.addLayout(ai_head)

        self.ai_feedback = FeedbackBanner()
        ai_layout.addWidget(self.ai_feedback)
        self.ai_container = QVBoxLayout()
        self.ai_container.setSpacing(8)
        ai_layout.addLayout(self.ai_container)
        ws_layout.addWidget(ai_card)

        # 04 / Inventory batches panel
        batches_card = QFrame()
        batches_card.setObjectName("surfaceCard")
        batches_layout = QVBoxLayout(batches_card)
        batches_layout.setContentsMargins(20, 18, 20, 18)
        batches_layout.setSpacing(12)
        batches_header = QHBoxLayout()
        self.batches_title = QLabel(t("seller_batches_title"))
        self.batches_title.setObjectName("sectionTitle")
        self.batches_refresh_btn = QPushButton(t("refresh"))
        self.batches_refresh_btn.clicked.connect(self.load_batches)
        batches_header.addWidget(self.batches_title)
        batches_header.addStretch(1)
        batches_header.addWidget(self.batches_refresh_btn)
        batches_layout.addLayout(batches_header)
        self.batches_state = FeedbackBanner()
        self.batches_action_feedback = FeedbackBanner()
        batches_layout.addWidget(self.batches_state)
        batches_layout.addWidget(self.batches_action_feedback)
        self.batches_container = QVBoxLayout()
        self.batches_container.setSpacing(10)
        batches_layout.addLayout(self.batches_container)
        ws_layout.addWidget(batches_card)

        # 05 / Orders panel
        orders_card = QFrame()
        orders_card.setObjectName("surfaceCard")
        orders_layout = QVBoxLayout(orders_card)
        orders_layout.setContentsMargins(20, 18, 20, 18)
        orders_layout.setSpacing(12)

        orders_header = QHBoxLayout()
        self.orders_title = QLabel(t("seller_orders_title"))
        self.orders_title.setObjectName("sectionTitle")
        self.orders_refresh_btn = QPushButton(t("refresh"))
        self.orders_refresh_btn.clicked.connect(lambda: self.load_orders(append=False))
        orders_header.addWidget(self.orders_title)
        orders_header.addStretch(1)
        orders_header.addWidget(self.orders_refresh_btn)
        orders_layout.addLayout(orders_header)

        self.orders_state = FeedbackBanner()
        self.orders_action_feedback = FeedbackBanner()
        orders_layout.addWidget(self.orders_state)
        orders_layout.addWidget(self.orders_action_feedback)

        self.orders_container = QVBoxLayout()
        self.orders_container.setSpacing(10)
        orders_layout.addLayout(self.orders_container)

        self.orders_more_btn = QPushButton(t("show_more"))
        self.orders_more_btn.setVisible(False)
        self.orders_more_btn.clicked.connect(lambda: self.load_orders(append=True))
        orders_layout.addWidget(self.orders_more_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        ws_layout.addWidget(orders_card)
        self.root.addWidget(self.workspace)
        self.footer = SiteFooter()
        self.root.addWidget(self.footer)
        self.root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        page_wrap.addStretch(1)
        page_wrap.addWidget(content, stretch=100)
        page_wrap.addStretch(1)
        scroll.setWidget(page)
        outer.addWidget(scroll)

    def _populate_store_type_combo(self) -> None:
        current = self.store_type_combo.currentData() if self.store_type_combo.count() else "restaurant"
        self.store_type_combo.clear()
        for key, lbl in store_type_options():
            self.store_type_combo.addItem(lbl, key)
        idx = self.store_type_combo.findData(current)
        if idx >= 0:
            self.store_type_combo.setCurrentIndex(idx)

    def _populate_unit_combo(self) -> None:
        current = self.unit_combo.currentData() if self.unit_combo.count() else "portion"
        self.unit_combo.clear()
        for val, lbl in unit_options():
            self.unit_combo.addItem(lbl, val)
        idx = self.unit_combo.findData(current)
        if idx >= 0:
            self.unit_combo.setCurrentIndex(idx)

    def _load_categories(self) -> None:
        try:
            self.categories = self.api.list_categories()
        except ApiError:
            self.categories = []
        current = self.category_combo.currentData() if self.category_combo.count() else None
        self.category_combo.clear()
        self.category_combo.addItem("—", None)
        for cat in self.categories:
            self.category_combo.addItem(cat["name"], cat["slug"])
        if current is not None:
            idx = self.category_combo.findData(current)
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)

    def retranslate_ui(self) -> None:
        if self.back_btn is not None:
            self.back_btn.setText(t("back_to_catalog"))
        self.heading.setText(t("seller_title"))
        self.subtitle.setText(t("seller_subtitle"))
        self.gate_title.setText(t("seller_gate_title"))
        self.gate_register_btn.setText(t("seller_gate_register"))
        self.step1_lbl.setText(t("seller_step_store"))
        self.store_heading.setText(t("seller_store_heading"))
        self.edit_store_btn.setText(t("seller_store_edit_btn"))
        self.lbl_st_name.setText(t("seller_store_name"))
        self.lbl_st_type.setText(t("seller_store_type"))
        self._populate_store_type_combo()
        self.lbl_st_city.setText(t("seller_store_city"))
        self.lbl_st_addr.setText(t("seller_store_address"))
        self.lbl_st_phone.setText(t("seller_store_phone"))
        self.lbl_st_hours.setText(t("seller_store_hours"))
        self.lbl_st_desc.setText(t("seller_store_desc"))
        self.store_submit_btn.setText(t("seller_store_save"))
        self.store_cancel_edit_btn.setText(t("seller_store_cancel_edit"))
        self.step2_lbl.setText(t("seller_step_batch"))
        self.batch_heading.setText(t("seller_batch_heading"))
        self.lbl_prod_name.setText(t("seller_prod_name"))
        self.product_name_input.setPlaceholderText(t("seller_prod_name_ph"))
        self.lbl_prod_unit.setText(t("seller_prod_unit"))
        self._populate_unit_combo()
        self.lbl_prod_cat.setText(t("seller_prod_category"))
        self.lbl_prod_desc.setText(t("seller_prod_desc"))
        self.product_desc_input.setPlaceholderText(t("seller_prod_desc_ph"))
        self.lbl_prod_photo.setText(t("seller_prod_photo"))
        self.upload_photo_btn.setText(t("seller_upload_photo"))
        self.clear_photo_btn.setText(t("seller_clear_photo"))
        self.photo_status_lbl.setText(
            t("seller_photo_uploaded", url=self.uploaded_image_url)
            if self.uploaded_image_url
            else t("seller_photo_none")
        )
        self.lbl_qty.setText(t("seller_qty"))
        self.lbl_reg.setText(t("seller_reg_price"))
        self.lbl_disc.setText(t("seller_disc_price"))
        self.lbl_expires.setText(t("seller_expires_at"))
        self.publish_btn.setText(t("seller_publish_btn"))
        self.view_published_btn.setText(t("seller_view_catalog"))
        self.ai_step_lbl.setText(t("seller_ai_step"))
        self.ai_title_lbl.setText(t("seller_ai_title"))
        self.ai_refresh_btn.setText(t("refresh"))
        self.batches_title.setText(t("seller_batches_title"))
        self.batches_refresh_btn.setText(t("refresh"))
        self.orders_title.setText(t("seller_orders_title"))
        self.orders_refresh_btn.setText(t("refresh"))
        self.orders_more_btn.setText(t("show_more"))
        self.footer.retranslate_ui()
        if self.store is not None:
            self._render_store(self.store)
        if self.api.user and self.api.user.get("role") == "seller":
            self.load_ai_insights()
            self._render_batches()
            self._render_orders()

    def _reset_default_expiry(self) -> None:
        future = datetime.now() + timedelta(hours=24)
        self.expires_input.setDateTime(
            QDateTime(future.year, future.month, future.day, future.hour, future.minute, 0)
        )

    def reset_state(self) -> None:
        self.store = None
        self.editing_store = False
        self.uploaded_image_url = None
        self.published_product_name = None
        self.batches = []
        self.updating_batch_ids.clear()
        self.orders = []
        self.orders_offset = 0
        self.orders_has_more = False
        self.transitioning_order_ids.clear()
        self.last_insights = None
        self.store_name_input.clear()
        self.store_city_input.clear()
        self.store_address_input.clear()
        self.store_phone_input.clear()
        self.store_hours_input.clear()
        self.store_desc_input.clear()
        self.product_name_input.clear()
        self.product_desc_input.clear()
        self._clear_batch_photo()
        self.view_published_btn.setVisible(False)
        self.store_feedback.clear()
        self.publish_feedback.clear()
        self.ai_feedback.clear()
        self.batches_state.clear()
        self.batches_action_feedback.clear()
        self.orders_state.clear()
        self.orders_action_feedback.clear()
        self._clear_layout(self.ai_container)
        self._clear_layout(self.orders_container)
        self._clear_layout(self.batches_container)

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def refresh(self) -> None:
        user = self.api.user
        is_seller = user is not None and user.get("role") == "seller"
        self.gate_card.setVisible(not is_seller)
        self.workspace.setVisible(is_seller)

        if not is_seller:
            if user is not None:
                self.gate_message.setText(t("seller_gate_wrong_role"))
                self.gate_login_btn.setText(t("seller_gate_login_as"))
            else:
                self.gate_message.setText(t("seller_gate_guest"))
                self.gate_login_btn.setText(t("auth_submit_login"))
            return

        self.editing_store = False
        self._load_categories()
        self.store_form.setVisible(False)
        self.store_details.setVisible(False)
        self.batch_form.setVisible(False)
        self.batch_placeholder.setVisible(False)
        self.store_feedback.set_message(t("seller_store_loading"), "")

        try:
            store = self.api.get_seller_store()
        except ApiError as exc:
            self.store_feedback.set_message(translate_api_error(exc), "error")
        else:
            self._render_store(store)

        self.load_ai_insights()
        self.load_batches()
        self.load_orders(append=False)

    def _render_store(self, store: dict[str, Any] | None) -> None:
        self.store = store
        has_store = store is not None
        is_active = bool(store and store.get("is_active"))

        show_form = (not has_store) or self.editing_store
        self.store_form.setVisible(show_form)
        self.store_details.setVisible(has_store and not self.editing_store)
        self.store_cancel_edit_btn.setVisible(has_store and self.editing_store)
        self.batch_form.setVisible(is_active)
        self.batch_placeholder.setVisible(not is_active)

        if has_store:
            self.store_type_badge.setText(store_type_label(store.get("store_type")))
            self.store_name_label.setText(store["name"])
            self.store_location_label.setText(f"{store['city']} · {store['address']}")
            extras = []
            if store.get("phone"):
                extras.append(t("detail_phone", phone=store["phone"]))
            if store.get("working_hours"):
                extras.append(t("detail_hours", hours=store["working_hours"]))
            if store.get("description"):
                extras.append(store["description"])
            self.store_extra_label.setText("\n".join(extras))
            self.store_extra_label.setVisible(bool(extras))

            if not is_active:
                self.batch_placeholder.setText(t("seller_batch_placeholder_inactive"))
                self.store_feedback.set_message(t("seller_store_inactive"), "error")
            else:
                self.store_feedback.clear()
        else:
            self.batch_placeholder.setText(t("seller_batch_placeholder"))
            self.store_feedback.clear()

    def _enter_store_edit(self) -> None:
        if not self.store:
            return
        self.editing_store = True
        self.store_name_input.setText(self.store.get("name", ""))
        idx = self.store_type_combo.findData(self.store.get("store_type", "restaurant"))
        if idx >= 0:
            self.store_type_combo.setCurrentIndex(idx)
        self.store_city_input.setText(self.store.get("city", ""))
        self.store_address_input.setText(self.store.get("address", ""))
        self.store_phone_input.setText(self.store.get("phone") or "")
        self.store_hours_input.setText(self.store.get("working_hours") or "")
        self.store_desc_input.setPlainText(self.store.get("description") or "")
        self._render_store(self.store)

    def _cancel_store_edit(self) -> None:
        self.editing_store = False
        self._render_store(self.store)

    def _submit_store(self) -> None:
        name = self.store_name_input.text().strip()
        city = self.store_city_input.text().strip()
        address = self.store_address_input.text().strip()
        store_type = self.store_type_combo.currentData() or "restaurant"
        phone = self.store_phone_input.text().strip() or None
        hours = self.store_hours_input.text().strip() or None
        desc = self.store_desc_input.toPlainText().strip() or None

        if not name or not city or not address:
            self.store_feedback.set_message(t("seller_store_required_fields"), "error")
            return

        self.store_submit_btn.setDisabled(True)
        self.store_feedback.clear()
        is_update = self.store is not None and self.editing_store
        try:
            if is_update:
                store = self.api.update_seller_store(
                    name=name,
                    store_type=store_type,
                    city=city,
                    address=address,
                    phone=phone or "",
                    working_hours=hours or "",
                    description=desc or "",
                )
            else:
                store = self.api.create_seller_store(
                    name=name,
                    store_type=store_type,
                    city=city,
                    address=address,
                    phone=phone,
                    working_hours=hours,
                    description=desc,
                )
        except ApiError as exc:
            self.store_submit_btn.setDisabled(False)
            if exc.status_code == 409:
                self.refresh()
            else:
                self.store_feedback.set_message(translate_api_error(exc), "error")
            return

        self.store_submit_btn.setDisabled(False)
        self.editing_store = False
        self._render_store(store)
        self.store_feedback.set_message(
            t("seller_store_updated") if is_update else t("seller_store_created"),
            "success",
        )
        self.load_ai_insights()

    def _upload_batch_photo(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t("seller_upload_photo"),
            "",
            "Images (*.jpg *.jpeg *.png *.webp)",
        )
        if not file_path:
            return
        self.upload_photo_btn.setDisabled(True)
        self.publish_feedback.clear()
        try:
            res = self.api.upload_image(file_path)
        except ApiError as exc:
            self.upload_photo_btn.setDisabled(False)
            self.publish_feedback.set_message(translate_api_error(exc), "error")
            return
        self.upload_photo_btn.setDisabled(False)
        self.uploaded_image_url = res["image_url"]
        self.photo_status_lbl.setText(t("seller_photo_uploaded", url=self.uploaded_image_url))
        self.photo_preview.set_image_url(self.uploaded_image_url, api=self.api)
        self.clear_photo_btn.setVisible(True)

    def _clear_batch_photo(self) -> None:
        self.uploaded_image_url = None
        self.photo_status_lbl.setText(t("seller_photo_none"))
        self.photo_preview.set_image_url(None, api=self.api)
        self.clear_photo_btn.setVisible(False)

    def _submit_batch(self) -> None:
        name = self.product_name_input.text().strip()
        description = self.product_desc_input.toPlainText().strip()
        unit = self.unit_combo.currentData()
        category_slug = self.category_combo.currentData()
        qty = Decimal(f"{self.batch_qty_input.value():.3f}")
        regular_price = Decimal(f"{self.regular_price_input.value():.2f}")
        discount_price = Decimal(f"{self.discount_price_input.value():.2f}")

        self.view_published_btn.setVisible(False)
        if not name:
            self.publish_feedback.set_message(t("seller_err_name"), "error")
            return
        if discount_price > regular_price:
            self.publish_feedback.set_message(t("seller_err_price"), "error")
            return

        local_dt = self.expires_input.dateTime().toPython().astimezone()
        if local_dt <= datetime.now(timezone.utc):
            self.publish_feedback.set_message(t("seller_err_expiry"), "error")
            return

        self.publish_btn.setDisabled(True)
        self.publish_feedback.clear()
        try:
            result = self.api.publish_batch(
                product_name=name,
                unit=unit,
                description=description or None,
                quantity=format_decimal_api(qty, places=3),
                regular_price=format_decimal_api(regular_price, places=2),
                discount_price=format_decimal_api(discount_price, places=2),
                expires_at_iso=local_dt.astimezone(timezone.utc).isoformat(),
                image_url=self.uploaded_image_url,
                category_slug=category_slug,
            )
        except ApiError as exc:
            self.publish_btn.setDisabled(False)
            self.publish_feedback.set_message(translate_api_error(exc), "error")
            return

        self.publish_btn.setDisabled(False)
        self.published_product_name = result["product"]["name"]
        self.product_name_input.clear()
        self.product_desc_input.clear()
        self._clear_batch_photo()
        self._reset_default_expiry()
        self.publish_feedback.set_message(t("seller_published_ok", name=self.published_product_name), "success")
        self.view_published_btn.setVisible(True)
        self.load_batches()
        self.load_ai_insights()

    def _open_published_in_catalog(self) -> None:
        if self.published_product_name:
            self.on_view_published(self.published_product_name)

    # ==================== SELLER AI INSIGHTS ====================

    def load_ai_insights(self) -> dict[str, Any] | None:
        if not self.api.user or self.api.user.get("role") != "seller":
            return None
        self.ai_refresh_btn.setDisabled(True)
        self.ai_feedback.set_message(t("seller_ai_loading"), "")
        self._clear_layout(self.ai_container)
        try:
            data = self.api.get_seller_ai_insights(lang=get_lang())
        except ApiError as exc:
            self.ai_refresh_btn.setDisabled(False)
            self.ai_feedback.set_message(translate_api_error(exc), "error")
            return None

        self.ai_refresh_btn.setDisabled(False)
        self.last_insights = data
        self.ai_summary_lbl.setText(data.get("summary", ""))
        self.ai_feedback.clear()

        for ins in data.get("insights", []):
            card = QFrame()
            card.setObjectName("aiCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 12, 14, 12)
            cl.setSpacing(6)

            head = QHBoxLayout()
            head.setSpacing(8)
            p_title = QLabel(ins["product_name"])
            p_title.setStyleSheet("font-weight: 700; font-size: 15px;")
            risk = ins.get("risk_level", "low")
            r_badge = QLabel(risk_level_label(risk))
            r_badge.setObjectName("riskBadge")
            r_badge.setProperty("risk", risk)
            repolish(r_badge)
            head.addWidget(p_title)
            head.addStretch(1)
            head.addWidget(r_badge)
            cl.addLayout(head)

            metrics = QLabel(
                t(
                    "seller_ai_metrics",
                    hrs=float(ins.get("hours_left", 0)),
                    rem=int(round(float(ins.get("remaining_ratio", 0)) * 100)),
                    orders=int(ins.get("orders_count", 0)),
                    cur=format_money(ins["current_discount_price"]),
                    cur_pct=int(ins.get("current_discount_percent", 0)),
                    rec=format_money(ins["recommended_discount_price"]),
                    rec_pct=int(ins.get("recommended_discount_percent", 0)),
                )
            )
            metrics.setObjectName("mutedText")
            metrics.setWordWrap(True)
            cl.addWidget(metrics)

            expl = QLabel(ins.get("explanation", ""))
            expl.setWordWrap(True)
            cl.addWidget(expl)

            if ins.get("action") == "lower_price":
                rec_price = ins["recommended_discount_price"]
                bid = str(ins["batch_id"])
                pname = ins["product_name"]
                apply_btn = QPushButton(t("seller_ai_apply_price", price=format_money(rec_price)))
                apply_btn.setProperty("variant", "primary")
                apply_btn.clicked.connect(
                    lambda _=False, b_id=bid, rp=rec_price, pn=pname: self._apply_ai_price(b_id, rp, pn)
                )
                cl.addWidget(apply_btn, alignment=Qt.AlignmentFlag.AlignLeft)

            self.ai_container.addWidget(card)
        return data

    def _apply_ai_price(self, batch_id: str, recommended_price: Any, product_name: str) -> None:
        price_str = format_decimal_api(to_decimal(recommended_price), places=2)
        try:
            self.api.update_seller_batch(batch_id, discount_price=price_str)
        except ApiError as exc:
            self.ai_feedback.set_message(translate_api_error(exc), "error")
            return
        self.ai_feedback.set_message(
            t("seller_ai_applied", name=product_name, price=format_money(recommended_price)),
            "success",
        )
        self.load_batches()
        self.load_ai_insights()

    # ==================== SELLER BATCHES ====================

    def load_batches(self) -> list[dict[str, Any]]:
        if not self.api.user or self.api.user.get("role") != "seller":
            return []
        self.batches_refresh_btn.setDisabled(True)
        self.batches_state.set_message(t("seller_batches_loading"), "")
        try:
            self.batches = self.api.list_seller_batches()
        except ApiError as exc:
            self.batches_refresh_btn.setDisabled(False)
            self.batches_state.set_message(translate_api_error(exc), "error")
            return self.batches

        self._render_batches()
        if self.batches:
            self.batches_state.clear()
        else:
            self.batches_state.set_message(t("seller_batches_empty"), "")
        self.batches_refresh_btn.setDisabled(False)
        return self.batches

    def _render_batches(self) -> None:
        self._clear_layout(self.batches_container)
        for batch in self.batches:
            batch_id = str(batch["batch_id"])
            product = batch.get("product", {})
            status = batch["status"]
            currency = batch.get("currency", "KZT")

            card = QFrame()
            card.setObjectName("orderCard")
            outer_row = QHBoxLayout(card)
            outer_row.setContentsMargins(14, 12, 14, 12)
            outer_row.setSpacing(14)

            thumb = RemoteImageWidget(self.api, product.get("image_url"), height=78, radius=10.0)
            thumb.setFixedWidth(104)
            outer_row.addWidget(thumb, alignment=Qt.AlignmentFlag.AlignTop)

            layout = QVBoxLayout()
            layout.setSpacing(6)

            head = QHBoxLayout()
            head.setSpacing(8)
            title = QLabel(product.get("name", ""))
            title.setObjectName("productTitle")
            head.addWidget(title)
            if product.get("category_name"):
                cat_lbl = QLabel(product["category_name"])
                cat_lbl.setObjectName("categoryBadge")
                head.addWidget(cat_lbl)
            head.addStretch(1)
            pill = QLabel(batch_status_label(status))
            pill.setObjectName("statusPill")
            pill.setProperty("batchStatus", status)
            repolish(pill)
            head.addWidget(pill)
            layout.addLayout(head)

            info = QLabel(
                f"{t('card_stock', qty=format_quantity(batch['quantity_available']), unit=unit_label(product.get('unit', 'piece')))} · "
                f"{t('card_expires', dt=format_datetime(batch['expires_at']))}"
            )
            info.setObjectName("mutedText")
            info.setWordWrap(True)
            layout.addWidget(info)

            prices = QLabel(
                f"{format_money(batch['discount_price'], currency)}  (was {format_money(batch['regular_price'], currency)})"
            )
            prices.setStyleSheet("font-weight: 700; color: #244a31;")
            layout.addWidget(prices)

            actions = QHBoxLayout()
            actions.setSpacing(8)
            is_updating = batch_id in self.updating_batch_ids
            if status == "active":
                pause_btn = QPushButton(t("seller_batch_pause"))
                pause_btn.setDisabled(is_updating)
                pause_btn.clicked.connect(
                    lambda _=False, bid=batch_id: self._update_batch_status(bid, "paused")
                )
                actions.addWidget(pause_btn)
            elif status == "paused":
                activate_btn = QPushButton(t("seller_batch_activate"))
                activate_btn.setProperty("variant", "primary")
                activate_btn.setDisabled(is_updating)
                activate_btn.clicked.connect(
                    lambda _=False, bid=batch_id: self._update_batch_status(bid, "active")
                )
                actions.addWidget(activate_btn)

            edit_btn = QPushButton(t("seller_batch_edit"))
            edit_btn.setDisabled(is_updating)
            edit_btn.clicked.connect(lambda _=False, b=batch: self._edit_batch(b))
            actions.addWidget(edit_btn)

            del_btn = QPushButton(t("seller_batch_delete"))
            del_btn.setProperty("variant", "danger")
            del_btn.setDisabled(is_updating)
            del_btn.clicked.connect(
                lambda _=False, bid=batch_id, pname=product.get("name", ""): self._delete_batch(bid, pname)
            )
            actions.addWidget(del_btn)
            actions.addStretch(1)
            layout.addLayout(actions)

            outer_row.addLayout(layout, stretch=1)
            self.batches_container.addWidget(card)

    def _update_batch_status(self, batch_id: str, new_status: str) -> None:
        if batch_id in self.updating_batch_ids:
            return
        self.updating_batch_ids.add(batch_id)
        self.batches_action_feedback.clear()
        self._render_batches()
        try:
            updated = self.api.update_seller_batch(batch_id, status=new_status)
        except ApiError as exc:
            self.updating_batch_ids.discard(batch_id)
            self.batches_action_feedback.set_message(translate_api_error(exc), "error")
            self.load_batches()
            return

        self.updating_batch_ids.discard(batch_id)
        for index, batch in enumerate(self.batches):
            if str(batch["batch_id"]) == batch_id:
                self.batches[index] = updated
                break
        self._render_batches()
        self.batches_action_feedback.set_message(
            t("seller_batch_paused_ok") if new_status == "paused" else t("seller_batch_activated_ok"),
            "success",
        )
        self.load_ai_insights()

    def _edit_batch(self, batch: dict[str, Any]) -> None:
        dlg = EditBatchDialog(self.api, batch, self.categories, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.updated_batch is not None:
            bid = str(batch["batch_id"])
            for index, existing in enumerate(self.batches):
                if str(existing["batch_id"]) == bid:
                    self.batches[index] = dlg.updated_batch
                    break
            self._render_batches()
            self.batches_action_feedback.set_message(t("seller_batch_updated_ok"), "success")
            self.load_ai_insights()

    def _delete_batch(self, batch_id: str, product_name: str) -> None:
        ans = QMessageBox.question(
            self,
            t("seller_batch_delete"),
            t("seller_batch_delete_confirm", name=product_name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        try:
            res = self.api.delete_seller_batch(batch_id)
        except ApiError as exc:
            self.batches_action_feedback.set_message(translate_api_error(exc), "error")
            return
        self.batches = [b for b in self.batches if str(b["batch_id"]) != batch_id]
        self._render_batches()
        msg = t("seller_batch_archived_ok") if res.get("archived") else t("seller_batch_deleted_ok")
        self.batches_action_feedback.set_message(msg, "success")
        self.load_ai_insights()

    # ==================== SELLER ORDERS ====================

    def load_orders(self, *, append: bool = False) -> list[dict[str, Any]]:
        if not self.api.user or self.api.user.get("role") != "seller":
            return []
        start = self.orders_offset if append else 0
        self.orders_refresh_btn.setDisabled(True)
        self.orders_more_btn.setDisabled(True)
        if not self.orders or not append:
            self.orders_state.set_message(t("seller_orders_loading"), "")

        try:
            page = self.api.list_seller_orders(limit=ORDERS_PAGE_SIZE, offset=start)
        except ApiError as exc:
            self.orders_refresh_btn.setDisabled(False)
            self.orders_more_btn.setDisabled(False)
            if exc.status_code in {403, 404}:
                self.orders = []
                self.orders_offset = 0
                self.orders_has_more = False
                self._render_orders()
            self.orders_state.set_message(translate_api_error(exc), "error")
            return self.orders

        merged: dict[str, dict[str, Any]] = {str(o["id"]): o for o in (self.orders if append else [])}
        for order in page:
            merged[str(order["id"])] = order
        self.orders = list(merged.values())
        self.orders_offset = start + len(page)
        self.orders_has_more = len(page) == ORDERS_PAGE_SIZE
        self._render_orders()

        if self.orders:
            self.orders_state.clear()
        else:
            self.orders_state.set_message(t("seller_orders_empty"), "")

        self.orders_refresh_btn.setDisabled(False)
        self.orders_more_btn.setVisible(self.orders_has_more)
        self.orders_more_btn.setDisabled(False)
        return self.orders

    def _render_orders(self) -> None:
        self._clear_layout(self.orders_container)
        for order in self.orders:
            card = QFrame()
            card.setObjectName("orderCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(16, 14, 16, 14)
            layout.setSpacing(6)

            order_id = str(order["id"])
            code = f"OB-{order_id[:8].upper()}"
            status = order["status"]
            currency = order.get("currency", "KZT")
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

            meta = QLabel(
                f"{format_datetime(order['created_at'])} · "
                f"{fulfillment_label(fulfillment)} · {payment_method_label(pay_method)} · "
                f"{format_money(order['total_amount'], currency)}"
            )
            meta.setObjectName("mutedText")
            meta.setWordWrap(True)
            layout.addWidget(meta)

            if fulfillment == "delivery" and order.get("delivery_address"):
                addr_str = order["delivery_address"]
                if order.get("delivery_phone"):
                    addr_str += f" · {order['delivery_phone']}"
                addr_lbl = QLabel(f"📍 {addr_str}")
                addr_lbl.setObjectName("mutedText")
                addr_lbl.setWordWrap(True)
                layout.addWidget(addr_lbl)

            for item in order.get("items", []):
                line = QLabel(
                    f"• {item.get('product_name', '')} · "
                    f"{format_quantity(item['quantity'])} {unit_label(item.get('unit', 'piece'))} × "
                    f"{format_money(item['unit_price'], currency)}"
                )
                line.setWordWrap(True)
                layout.addWidget(line)

            btn_row = QHBoxLayout()
            btn_row.setSpacing(8)
            busy = order_id in self.transitioning_order_ids
            if status == "reserved":
                accept_btn = QPushButton(t("seller_order_accept"))
                accept_btn.setProperty("variant", "primary")
                accept_btn.setDisabled(busy)
                accept_btn.clicked.connect(lambda _=False, oid=order_id: self._transition_order(oid, "accept"))
                reject_btn = QPushButton(t("seller_order_reject"))
                reject_btn.setProperty("variant", "danger")
                reject_btn.setDisabled(busy)
                reject_btn.clicked.connect(lambda _=False, oid=order_id: self._transition_order(oid, "reject"))
                btn_row.addWidget(accept_btn)
                btn_row.addWidget(reject_btn)
            elif status == "accepted":
                ready_btn = QPushButton(t("seller_order_ready"))
                ready_btn.setProperty("variant", "primary")
                ready_btn.setDisabled(busy)
                ready_btn.clicked.connect(lambda _=False, oid=order_id: self._transition_order(oid, "ready"))
                complete_btn = QPushButton(t("seller_order_complete"))
                complete_btn.setDisabled(busy)
                complete_btn.clicked.connect(lambda _=False, oid=order_id: self._transition_order(oid, "complete"))
                btn_row.addWidget(ready_btn)
                btn_row.addWidget(complete_btn)
            elif status == "ready":
                complete_btn = QPushButton(t("seller_order_complete"))
                complete_btn.setProperty("variant", "primary")
                complete_btn.setDisabled(busy)
                complete_btn.clicked.connect(lambda _=False, oid=order_id: self._transition_order(oid, "complete"))
                btn_row.addWidget(complete_btn)
            if btn_row.count():
                btn_row.addStretch(1)
                layout.addLayout(btn_row)

            self.orders_container.addWidget(card)

    def _transition_order(self, order_id: str, action: str) -> None:
        if order_id in self.transitioning_order_ids:
            return
        self.transitioning_order_ids.add(order_id)
        self.orders_action_feedback.clear()
        self._render_orders()

        try:
            if action == "accept":
                updated = self.api.accept_seller_order(order_id)
                success = t("seller_order_accepted")
            elif action == "reject":
                updated = self.api.reject_seller_order(order_id)
                success = t("seller_order_rejected")
            elif action == "ready":
                updated = self.api.mark_seller_order_ready(order_id)
                success = t("seller_order_ready_ok")
            else:
                updated = self.api.complete_seller_order(order_id)
                success = t("seller_order_completed")
        except ApiError as exc:
            self.transitioning_order_ids.discard(order_id)
            self.orders_action_feedback.set_message(translate_api_error(exc), "error")
            if exc.status_code in {404, 409}:
                self.load_orders(append=False)
            else:
                self._render_orders()
            return

        self.transitioning_order_ids.discard(order_id)
        for order in self.orders:
            if str(order["id"]) == order_id:
                order["status"] = updated["status"]
        self._render_orders()
        self.orders_action_feedback.set_message(
            t("seller_order_done_msg", num=order_id[:8].upper(), action=success),
            "success",
        )
