from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
import hashlib
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QButtonGroup,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .formatting import (
    discount_percent,
    format_datetime,
    format_decimal_api,
    format_expiry_countdown,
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
from .widgets import FeedbackBanner, FormSymbol, RemoteImageWidget, SiteFooter, repolish


DELIVERY_BASE_FEE = Decimal("500.00")
FREE_DELIVERY_THRESHOLD = Decimal("3000.00")


@dataclass
class CartItem:
    batch_id: str
    store_id: str
    store_name: str
    store_type: str
    store_city: str
    store_address: str
    name: str
    unit: str
    regular_price: Decimal
    discount_price: Decimal
    available: Decimal
    quantity: Decimal
    expires_at: str
    image_url: str | None = None
    currency: str = "KZT"


def cart_item_from_batch(batch: dict[str, Any], quantity: Decimal | None = None) -> CartItem:
    avail = to_decimal(batch["quantity_available"])
    default_qty = avail if avail < Decimal("1") else Decimal("1")
    qty = quantity if (quantity is not None and quantity > 0) else default_qty
    if avail > 0 and qty > avail:
        qty = avail
    store = batch["store"]
    product = batch["product"]
    return CartItem(
        batch_id=str(batch["batch_id"]),
        store_id=str(batch["store_id"]),
        store_name=store["name"],
        store_type=store.get("store_type", "grocery"),
        store_city=store["city"],
        store_address=store["address"],
        name=product["name"],
        unit=product["unit"],
        regular_price=to_decimal(batch["regular_price"]),
        discount_price=to_decimal(batch["discount_price"]),
        available=avail,
        quantity=qty,
        expires_at=batch["expires_at"],
        image_url=product.get("image_url"),
        currency=batch.get("currency", "KZT"),
    )


def compute_store_delivery_fee(fulfillment_method: str, store_subtotal: Decimal) -> Decimal:
    if fulfillment_method != "delivery":
        return Decimal("0.00")
    if store_subtotal >= FREE_DELIVERY_THRESHOLD:
        return Decimal("0.00")
    return DELIVERY_BASE_FEE


class PickupCodeWidget(QWidget):
    """Deterministic visual pickup matrix rendered natively in PySide6."""

    def __init__(self, code: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._code = code
        self.setFixedSize(136, 136)

    def set_code(self, code: str) -> None:
        self._code = code
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        painter.setPen(QColor("#d9dacb"))
        painter.drawRect(0, 0, self.width() - 1, self.height() - 1)

        grid = 13
        margin = 12
        cell = (self.width() - margin * 2) // grid
        digest = hashlib.sha256(self._code.encode("utf-8")).digest()
        bits = "".join(f"{byte:08b}" for byte in digest)

        def is_finder(r: int, c: int) -> bool:
            for fr, fc in ((0, 0), (0, grid - 4), (grid - 4, 0)):
                if fr <= r < fr + 4 and fc <= c < fc + 4:
                    return True
            return False

        dark = QColor("#244a31")
        idx = 0
        for r in range(grid):
            for c in range(grid):
                x = margin + c * cell
                y = margin + r * cell
                if is_finder(r, c):
                    lr = r if r < 4 else r - (grid - 4)
                    lc = c if c < 4 else c - (grid - 4)
                    border = lr in (0, 3) or lc in (0, 3)
                    center = lr in (1, 2) and lc in (1, 2)
                    if border or center:
                        painter.fillRect(x, y, cell, cell, dark)
                else:
                    if bits[idx % len(bits)] == "1":
                        painter.fillRect(x, y, cell, cell, dark)
                    idx += 1
        painter.end()


class StepperBar(QWidget):
    """Retranslatable 3-step checkout progress indicator."""

    def __init__(self, active_step: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.active_step = active_step
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.chips: list[tuple[int, str, QLabel]] = []

        steps = [(1, "step_1"), (2, "step_2"), (3, "step_3")]
        for idx, (num, key) in enumerate(steps):
            chip = QLabel(t(key))
            chip.setObjectName("stepperChip")
            chip.setProperty("active", "true" if num == active_step else "false")
            chip.setProperty("done", "true" if num < active_step else "false")
            repolish(chip)
            layout.addWidget(chip)
            self.chips.append((num, key, chip))
            if idx < len(steps) - 1:
                arrow = QLabel("→")
                arrow.setObjectName("mutedText")
                layout.addWidget(arrow)
        layout.addStretch(1)

    def retranslate_ui(self) -> None:
        for _, key, chip in self.chips:
            chip.setText(t(key))


class ProductDetailView(QWidget):
    """Full-page product detail screen with cover image, venue metadata, and add-to-cart."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_back: Callable[[], None],
        on_add_to_cart: Callable[[dict[str, Any], Decimal, bool], None],
        on_switch_to_buyer: Callable[[dict[str, Any]], None],
        on_toggle_favorite: Callable[[str], bool],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_back = on_back
        self.on_add_to_cart = on_add_to_cart
        self.on_switch_to_buyer = on_switch_to_buyer
        self.on_toggle_favorite = on_toggle_favorite

        self.batch: dict[str, Any] | None = None
        self.is_favorite = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        page = QWidget()
        wrap = QHBoxLayout(page)
        wrap.setContentsMargins(32, 24, 32, 24)
        wrap.setAlignment(Qt.AlignmentFlag.AlignTop)

        inner = QWidget()
        inner.setMaximumWidth(1160)
        root = QVBoxLayout(inner)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)

        self.back_btn = QPushButton(t("back_to_catalog"))
        self.back_btn.setProperty("variant", "link")
        self.back_btn.clicked.connect(self.on_back)
        root.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        cols = QHBoxLayout()
        cols.setSpacing(22)

        # Left column: photo cover + badges + title + description + info
        left_card = QFrame()
        left_card.setObjectName("surfaceCard")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(24, 22, 24, 22)
        left_layout.setSpacing(14)

        self.cover_image = RemoteImageWidget(self.api, None, height=250, radius=14.0, top_only=False)
        left_layout.addWidget(self.cover_image)

        badge_row = QHBoxLayout()
        badge_row.setSpacing(8)
        self.venue_badge = QLabel()
        self.venue_badge.setObjectName("venueBadge")
        self.category_badge = QLabel()
        self.category_badge.setObjectName("categoryBadge")
        self.unit_badge = QLabel()
        self.unit_badge.setObjectName("unitBadge")
        self.discount_badge = QLabel()
        self.discount_badge.setObjectName("discountBadge")
        self.expiry_pill = QLabel()
        self.expiry_pill.setObjectName("expiryPill")
        self.fav_btn = QPushButton()
        self.fav_btn.setObjectName("favButton")
        self.fav_btn.clicked.connect(self._toggle_fav)
        badge_row.addWidget(self.venue_badge)
        badge_row.addWidget(self.category_badge)
        badge_row.addWidget(self.unit_badge)
        badge_row.addWidget(self.discount_badge)
        badge_row.addWidget(self.expiry_pill)
        badge_row.addStretch(1)
        badge_row.addWidget(self.fav_btn)
        left_layout.addLayout(badge_row)

        self.title_label = QLabel()
        self.title_label.setObjectName("pageTitle")
        self.title_label.setWordWrap(True)
        left_layout.addWidget(self.title_label)

        self.desc_label = QLabel()
        self.desc_label.setWordWrap(True)
        left_layout.addWidget(self.desc_label)

        good_box = QFrame()
        good_box.setObjectName("storeSummary")
        good_layout = QVBoxLayout(good_box)
        good_layout.setContentsMargins(16, 14, 16, 14)
        good_layout.setSpacing(6)
        self.good_title = QLabel(t("detail_good_to_know"))
        self.good_title.setObjectName("unitBadge")
        self.expiry_info = QLabel()
        self.stock_info = QLabel()
        self.policy_info = QLabel(t("detail_policy"))
        self.policy_info.setObjectName("mutedText")
        self.policy_info.setWordWrap(True)
        good_layout.addWidget(self.good_title)
        good_layout.addWidget(self.expiry_info)
        good_layout.addWidget(self.stock_info)
        good_layout.addWidget(self.policy_info)
        left_layout.addWidget(good_box)
        left_layout.addStretch(1)

        # Right column: price, store info, quantity, add to cart
        right_card = QFrame()
        right_card.setObjectName("surfaceCard")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(24, 22, 24, 22)
        right_layout.setSpacing(14)

        price_row = QHBoxLayout()
        price_row.setSpacing(10)
        self.price_label = QLabel()
        self.price_label.setObjectName("priceLabel")
        self.old_price_label = QLabel()
        self.old_price_label.setObjectName("oldPriceLabel")
        price_row.addWidget(self.price_label)
        price_row.addWidget(self.old_price_label)
        price_row.addStretch(1)
        right_layout.addLayout(price_row)

        self.savings_label = QLabel()
        self.savings_label.setObjectName("savingsText")
        right_layout.addWidget(self.savings_label)

        addr_box = QFrame()
        addr_box.setObjectName("storeSummary")
        addr_layout = QVBoxLayout(addr_box)
        addr_layout.setContentsMargins(16, 14, 16, 14)
        addr_layout.setSpacing(5)
        addr_head = QHBoxLayout()
        addr_head.addWidget(FormSymbol("⌂"))
        addr_col = QVBoxLayout()
        addr_col.setSpacing(2)
        self.addr_kicker = QLabel(t("detail_pickup_kicker"))
        self.addr_kicker.setObjectName("stepLabel")
        self.store_name_label = QLabel()
        self.store_name_label.setObjectName("productTitle")
        self.store_name_label.setWordWrap(True)
        self.store_address_label = QLabel()
        self.store_address_label.setObjectName("mutedText")
        self.store_address_label.setWordWrap(True)
        self.store_contact_label = QLabel()
        self.store_contact_label.setObjectName("mutedText")
        self.store_contact_label.setWordWrap(True)
        addr_col.addWidget(self.addr_kicker)
        addr_col.addWidget(self.store_name_label)
        addr_col.addWidget(self.store_address_label)
        addr_col.addWidget(self.store_contact_label)
        addr_head.addLayout(addr_col, stretch=1)
        addr_layout.addLayout(addr_head)

        self.delivery_note = QLabel(t("detail_delivery_note"))
        self.delivery_note.setObjectName("mutedText")
        self.delivery_note.setWordWrap(True)
        addr_layout.addWidget(self.delivery_note)
        right_layout.addWidget(addr_box)

        self.qty_label = QLabel()
        right_layout.addWidget(self.qty_label)

        self.qty_input = QDoubleSpinBox()
        self.qty_input.setDecimals(3)
        self.qty_input.setMinimum(0.001)
        self.qty_input.setMaximum(999_999_999.999)
        right_layout.addWidget(self.qty_input)

        self.seller_hint = QLabel(t("card_seller_hint"))
        self.seller_hint.setObjectName("sellerBookingHint")
        self.seller_hint.setWordWrap(True)
        right_layout.addWidget(self.seller_hint)

        self.switch_buyer_btn = QPushButton(t("card_switch_buyer"))
        self.switch_buyer_btn.clicked.connect(self._handle_switch)
        right_layout.addWidget(self.switch_buyer_btn)

        self.add_cart_btn = QPushButton(t("card_add_cart"))
        self.add_cart_btn.clicked.connect(lambda: self._handle_add(go_checkout=False))
        right_layout.addWidget(self.add_cart_btn)

        self.buy_now_btn = QPushButton(t("detail_buy_now"))
        self.buy_now_btn.setProperty("variant", "primary")
        self.buy_now_btn.clicked.connect(lambda: self._handle_add(go_checkout=True))
        right_layout.addWidget(self.buy_now_btn)
        right_layout.addStretch(1)

        cols.addWidget(left_card, stretch=11)
        cols.addWidget(right_card, stretch=10)
        root.addLayout(cols)
        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        wrap.addStretch(1)
        wrap.addWidget(inner, stretch=100)
        wrap.addStretch(1)
        scroll.setWidget(page)

    def retranslate_ui(self) -> None:
        self.back_btn.setText(t("back_to_catalog"))
        self.good_title.setText(t("detail_good_to_know"))
        self.policy_info.setText(t("detail_policy"))
        self.addr_kicker.setText(t("detail_pickup_kicker"))
        self.delivery_note.setText(t("detail_delivery_note"))
        self.seller_hint.setText(t("card_seller_hint"))
        self.switch_buyer_btn.setText(t("card_switch_buyer"))
        self.add_cart_btn.setText(t("card_add_cart"))
        self.buy_now_btn.setText(t("detail_buy_now"))
        self.footer.retranslate_ui()
        if self.batch is not None:
            try:
                fresh = self.api.get_catalog_batch(str(self.batch["batch_id"]))
                self.batch = fresh
            except ApiError:
                pass
            self.set_batch(self.batch, is_favorite=self.is_favorite)

    def set_batch(self, batch: dict[str, Any], *, is_favorite: bool) -> None:
        self.batch = batch
        self.is_favorite = is_favorite
        self.feedback.clear()

        product = batch["product"]
        store = batch["store"]
        unit_text = unit_label(product["unit"])
        venue_text = store_type_label(store.get("store_type"))
        reg = to_decimal(batch["regular_price"])
        disc = to_decimal(batch["discount_price"])
        avail = to_decimal(batch["quantity_available"])
        pct = discount_percent(reg, disc)
        currency = batch.get("currency", "KZT")

        self.cover_image._placeholder_text = venue_text
        self.cover_image.set_image_url(product.get("image_url"), api=self.api)

        self.venue_badge.setText(venue_text)
        cat_name = product.get("category_name")
        self.category_badge.setText(cat_name or "")
        self.category_badge.setVisible(bool(cat_name))
        self.unit_badge.setText(unit_text)
        self.discount_badge.setText(f"−{pct}%")
        self.discount_badge.setVisible(pct > 0)

        cd_text, urgency = format_expiry_countdown(batch["expires_at"])
        self.expiry_pill.setText(f"⏱ {cd_text}")
        self.expiry_pill.setProperty("urgency", urgency)
        repolish(self.expiry_pill)

        self.title_label.setText(product["name"])
        self.desc_label.setText(product.get("description") or t("detail_no_desc"))
        self.expiry_info.setText(t("detail_expiry", dt=format_datetime(batch["expires_at"])))
        self.stock_info.setText(t("detail_stock", qty=format_quantity(avail), unit=unit_text))

        self.price_label.setText(format_money(disc, currency))
        self.old_price_label.setText(format_money(reg, currency))
        self.old_price_label.setVisible(reg > disc)
        saving = max(Decimal("0"), reg - disc)
        self.savings_label.setText(t("detail_saving_unit", amount=format_money(saving, currency)))
        self.savings_label.setVisible(saving > 0)

        self.store_name_label.setText(f"{store['name']} ({venue_text})")
        self.store_address_label.setText(f"{store['city']}, {store['address']}")
        contacts = []
        if store.get("phone"):
            contacts.append(t("detail_phone", phone=store["phone"]))
        if store.get("working_hours"):
            contacts.append(t("detail_hours", hours=store["working_hours"]))
        self.store_contact_label.setText(" · ".join(contacts))
        self.store_contact_label.setVisible(bool(contacts))

        self.qty_label.setText(t("detail_qty_label", unit=unit_text))
        self.qty_input.setSingleStep(1.0 if product["unit"] != "kg" else 0.5)
        self.qty_input.setMaximum(max(float(avail), 0.001))
        self.qty_input.setValue(float(avail if avail < Decimal("1") else Decimal("1")))

        role = self.api.user.get("role") if self.api.user else None
        is_seller = role == "seller"
        is_buyer = role == "buyer"

        self.fav_btn.setVisible(is_buyer)
        self._sync_fav()
        self.seller_hint.setVisible(is_seller)
        self.switch_buyer_btn.setVisible(is_seller)
        self.qty_label.setVisible(not is_seller)
        self.qty_input.setVisible(not is_seller)
        self.add_cart_btn.setVisible(not is_seller)
        self.buy_now_btn.setVisible(not is_seller)

    def _sync_fav(self) -> None:
        self.fav_btn.setText(t("card_fav_saved") if self.is_favorite else t("card_fav_unsaved"))
        self.fav_btn.setProperty("saved", "true" if self.is_favorite else "false")
        repolish(self.fav_btn)

    def _toggle_fav(self) -> None:
        if not self.batch:
            return
        self.is_favorite = self.on_toggle_favorite(str(self.batch["batch_id"]))
        self._sync_fav()

    def _handle_switch(self) -> None:
        if self.batch:
            self.on_switch_to_buyer(self.batch)

    def _handle_add(self, *, go_checkout: bool) -> None:
        if not self.batch:
            return
        qty = to_decimal(f"{self.qty_input.value():.3f}")
        self.on_add_to_cart(self.batch, qty, go_checkout)
        if not go_checkout:
            self.feedback.set_message(
                t(
                    "detail_added",
                    name=self.batch["product"]["name"],
                    qty=format_quantity(qty),
                    unit=unit_label(self.batch["product"]["unit"]),
                ),
                "success",
            )


class CheckoutView(QWidget):
    """Multi-store Cart & Checkout screen with Pickup/Delivery, Delivery Phone, and Sandbox Online Payment."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_back_to_catalog: Callable[[], None],
        on_request_buyer_auth: Callable[[str], None],
        on_order_confirmed: Callable[[dict[str, Any]], None],
        on_cart_changed: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_back_to_catalog = on_back_to_catalog
        self.on_request_buyer_auth = on_request_buyer_auth
        self.on_order_confirmed = on_order_confirmed
        self.on_cart_changed = on_cart_changed

        self.cart_items: list[CartItem] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        page = QWidget()
        wrap = QHBoxLayout(page)
        wrap.setContentsMargins(32, 24, 32, 24)
        wrap.setAlignment(Qt.AlignmentFlag.AlignTop)

        inner = QWidget()
        inner.setMaximumWidth(1160)
        root = QVBoxLayout(inner)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)

        self.back_btn = QPushButton(t("back_to_catalog"))
        self.back_btn.setProperty("variant", "link")
        self.back_btn.clicked.connect(self.on_back_to_catalog)
        root.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.page_title = QLabel(t("checkout_title"))
        self.page_title.setObjectName("pageTitle")
        root.addWidget(self.page_title)

        self.stepper = StepperBar(active_step=2)
        root.addWidget(self.stepper)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        # Empty cart panel
        self.empty_card = QFrame()
        self.empty_card.setObjectName("emptyStateCard")
        empty_layout = QVBoxLayout(self.empty_card)
        empty_layout.setContentsMargins(28, 40, 28, 40)
        empty_layout.setSpacing(12)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_title = QLabel(t("checkout_empty_title"))
        self.empty_title.setObjectName("sectionTitle")
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_sub = QLabel(t("checkout_empty_sub"))
        self.empty_sub.setObjectName("mutedText")
        self.empty_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.go_cat_btn = QPushButton(t("checkout_go_catalog"))
        self.go_cat_btn.setProperty("variant", "primary")
        self.go_cat_btn.clicked.connect(self.on_back_to_catalog)
        empty_layout.addWidget(self.empty_title)
        empty_layout.addWidget(self.empty_sub)
        empty_layout.addWidget(self.go_cat_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.empty_card)

        # Main 2-column checkout body
        self.checkout_body = QWidget()
        cols = QHBoxLayout(self.checkout_body)
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(22)

        # --- LEFT COLUMN ---
        left_col = QVBoxLayout()
        left_col.setSpacing(16)

        # 1. Multi-store grouped Cart items card
        items_card = QFrame()
        items_card.setObjectName("surfaceCard")
        ic_layout = QVBoxLayout(items_card)
        ic_layout.setContentsMargins(22, 18, 22, 18)
        ic_layout.setSpacing(12)
        items_head = QHBoxLayout()
        self.items_step = QLabel(t("checkout_step_items"))
        self.items_step.setObjectName("stepLabel")
        self.clear_cart_btn = QPushButton(t("checkout_clear_cart"))
        self.clear_cart_btn.setProperty("variant", "link")
        self.clear_cart_btn.clicked.connect(self.clear_cart)
        items_head.addWidget(self.items_step)
        items_head.addStretch(1)
        items_head.addWidget(self.clear_cart_btn)
        ic_layout.addLayout(items_head)

        self.items_list_layout = QVBoxLayout()
        self.items_list_layout.setSpacing(12)
        ic_layout.addLayout(self.items_list_layout)
        left_col.addWidget(items_card)

        # 2. Fulfillment card
        fulfill_card = QFrame()
        fulfill_card.setObjectName("surfaceCard")
        fc_layout = QVBoxLayout(fulfill_card)
        fc_layout.setContentsMargins(22, 18, 22, 18)
        fc_layout.setSpacing(12)
        self.fc_step = QLabel(t("checkout_step_fulfill"))
        self.fc_step.setObjectName("stepLabel")
        fc_layout.addWidget(self.fc_step)

        self.fulfillment_group = QButtonGroup(self)
        radio_row = QHBoxLayout()
        radio_row.setSpacing(12)

        pickup_opt = QFrame()
        pickup_opt.setObjectName("optionCard")
        po_layout = QVBoxLayout(pickup_opt)
        po_layout.setContentsMargins(14, 12, 14, 12)
        self.pickup_radio = QRadioButton(t("checkout_pickup_opt"))
        self.pickup_radio.setChecked(True)
        self.po_sub = QLabel(t("checkout_pickup_sub"))
        self.po_sub.setObjectName("mutedText")
        self.po_sub.setWordWrap(True)
        po_layout.addWidget(self.pickup_radio)
        po_layout.addWidget(self.po_sub)

        delivery_opt = QFrame()
        delivery_opt.setObjectName("optionCard")
        do_layout = QVBoxLayout(delivery_opt)
        do_layout.setContentsMargins(14, 12, 14, 12)
        self.delivery_radio = QRadioButton(t("checkout_delivery_opt"))
        self.do_sub = QLabel(t("checkout_delivery_sub"))
        self.do_sub.setObjectName("mutedText")
        self.do_sub.setWordWrap(True)
        do_layout.addWidget(self.delivery_radio)
        do_layout.addWidget(self.do_sub)

        self.fulfillment_group.addButton(self.pickup_radio)
        self.fulfillment_group.addButton(self.delivery_radio)
        self.pickup_radio.toggled.connect(self._sync_fulfillment_ui)

        radio_row.addWidget(pickup_opt, stretch=1)
        radio_row.addWidget(delivery_opt, stretch=1)
        fc_layout.addLayout(radio_row)

        # Pickup addresses list
        self.pickup_address_box = QFrame()
        self.pickup_address_box.setObjectName("storeSummary")
        pa_layout = QVBoxLayout(self.pickup_address_box)
        pa_layout.setContentsMargins(16, 14, 16, 14)
        pa_layout.setSpacing(4)
        self.pa_title = QLabel(t("checkout_pickup_title"))
        self.pa_title.setObjectName("unitBadge")
        self.pickup_addrs_label = QLabel()
        self.pickup_addrs_label.setWordWrap(True)
        self.pa_note = QLabel(t("checkout_pickup_note"))
        self.pa_note.setObjectName("mutedText")
        self.pa_note.setWordWrap(True)
        pa_layout.addWidget(self.pa_title)
        pa_layout.addWidget(self.pickup_addrs_label)
        pa_layout.addWidget(self.pa_note)
        fc_layout.addWidget(self.pickup_address_box)

        # Delivery address + phone inputs
        self.delivery_address_box = QWidget()
        da_layout = QVBoxLayout(self.delivery_address_box)
        da_layout.setContentsMargins(0, 4, 0, 0)
        da_layout.setSpacing(6)
        self.lbl_deliv_addr = QLabel(t("checkout_delivery_addr"))
        self.delivery_address_input = QLineEdit()
        self.delivery_address_input.setMaxLength(500)
        self.delivery_address_input.setPlaceholderText(t("checkout_delivery_addr_ph"))
        da_layout.addWidget(self.lbl_deliv_addr)
        da_layout.addWidget(self.delivery_address_input)

        self.lbl_deliv_phone = QLabel(t("checkout_delivery_phone"))
        self.delivery_phone_input = QLineEdit()
        self.delivery_phone_input.setMaxLength(32)
        self.delivery_phone_input.setPlaceholderText(t("checkout_delivery_phone_ph"))
        da_layout.addWidget(self.lbl_deliv_phone)
        da_layout.addWidget(self.delivery_phone_input)
        self.delivery_address_box.setVisible(False)
        fc_layout.addWidget(self.delivery_address_box)

        left_col.addWidget(fulfill_card)

        # 3. Payment Method Card (all 3 methods enabled: Pay on Pickup, Card Sandbox, Kaspi QR Sandbox)
        pay_card = QFrame()
        pay_card.setObjectName("surfaceCard")
        pc_layout = QVBoxLayout(pay_card)
        pc_layout.setContentsMargins(22, 18, 22, 18)
        pc_layout.setSpacing(10)
        self.pc_step = QLabel(t("checkout_step_payment"))
        self.pc_step.setObjectName("stepLabel")
        pc_layout.addWidget(self.pc_step)

        self.payment_group = QButtonGroup(self)

        # Option 1: Pay on pickup
        pay_pickup_box = QFrame()
        pay_pickup_box.setObjectName("optionCard")
        pp_layout = QVBoxLayout(pay_pickup_box)
        pp_layout.setContentsMargins(14, 10, 14, 10)
        self.pay_pickup_radio = QRadioButton(t("checkout_pay_pickup"))
        self.pay_pickup_radio.setChecked(True)
        self.pp_sub = QLabel(t("checkout_pay_pickup_sub"))
        self.pp_sub.setObjectName("mutedText")
        pp_layout.addWidget(self.pay_pickup_radio)
        pp_layout.addWidget(self.pp_sub)

        # Option 2: Bank Card (Sandbox)
        pay_card_box = QFrame()
        pay_card_box.setObjectName("optionCard")
        pcard_layout = QVBoxLayout(pay_card_box)
        pcard_layout.setContentsMargins(14, 10, 14, 10)
        pcard_layout.setSpacing(8)
        self.pay_card_radio = QRadioButton(t("checkout_pay_card"))
        self.pcard_sub = QLabel(t("checkout_pay_card_sub"))
        self.pcard_sub.setObjectName("mutedText")
        self.pcard_sub.setWordWrap(True)
        pcard_layout.addWidget(self.pay_card_radio)
        pcard_layout.addWidget(self.pcard_sub)

        self.card_fields_box = QFrame()
        self.card_fields_box.setObjectName("storeSummary")
        cf_layout = QVBoxLayout(self.card_fields_box)
        cf_layout.setContentsMargins(12, 10, 12, 10)
        cf_layout.setSpacing(8)

        self.sandbox_notice_lbl = QLabel(t("checkout_sandbox_notice"))
        self.sandbox_notice_lbl.setObjectName("mutedText")
        self.sandbox_notice_lbl.setWordWrap(True)
        cf_layout.addWidget(self.sandbox_notice_lbl)

        self.lbl_card_num = QLabel(t("checkout_card_number"))
        self.card_number_input = QLineEdit()
        self.card_number_input.setPlaceholderText("4242 4242 4242 4242")
        self.card_number_input.setMaxLength(25)
        cf_layout.addWidget(self.lbl_card_num)
        cf_layout.addWidget(self.card_number_input)

        card_row = QHBoxLayout()
        exp_col = QVBoxLayout()
        self.lbl_card_exp = QLabel(t("checkout_card_expiry"))
        self.card_expiry_input = QLineEdit()
        self.card_expiry_input.setPlaceholderText("12/29")
        self.card_expiry_input.setMaxLength(7)
        exp_col.addWidget(self.lbl_card_exp)
        exp_col.addWidget(self.card_expiry_input)

        cvc_col = QVBoxLayout()
        self.lbl_card_cvc = QLabel(t("checkout_card_cvc"))
        self.card_cvc_input = QLineEdit()
        self.card_cvc_input.setPlaceholderText("123")
        self.card_cvc_input.setMaxLength(4)
        cvc_col.addWidget(self.lbl_card_cvc)
        cvc_col.addWidget(self.card_cvc_input)

        card_row.addLayout(exp_col, stretch=1)
        card_row.addLayout(cvc_col, stretch=1)
        cf_layout.addLayout(card_row)

        self.fill_test_card_btn = QPushButton(t("checkout_fill_test_card"))
        self.fill_test_card_btn.clicked.connect(self._fill_test_card)
        cf_layout.addWidget(self.fill_test_card_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        self.card_fields_box.setVisible(False)
        pcard_layout.addWidget(self.card_fields_box)

        # Option 3: Kaspi QR (Sandbox)
        pay_kaspi_box = QFrame()
        pay_kaspi_box.setObjectName("optionCard")
        pk_layout = QVBoxLayout(pay_kaspi_box)
        pk_layout.setContentsMargins(14, 10, 14, 10)
        pk_layout.setSpacing(6)
        self.pay_kaspi_radio = QRadioButton(t("checkout_pay_kaspi"))
        self.pk_sub = QLabel(t("checkout_pay_kaspi_sub"))
        self.pk_sub.setObjectName("mutedText")
        self.pk_sub.setWordWrap(True)
        self.kaspi_notice = QLabel(t("checkout_kaspi_notice"))
        self.kaspi_notice.setObjectName("sellerBookingHint")
        self.kaspi_notice.setWordWrap(True)
        self.kaspi_notice.setVisible(False)
        pk_layout.addWidget(self.pay_kaspi_radio)
        pk_layout.addWidget(self.pk_sub)
        pk_layout.addWidget(self.kaspi_notice)

        self.payment_group.addButton(self.pay_pickup_radio)
        self.payment_group.addButton(self.pay_card_radio)
        self.payment_group.addButton(self.pay_kaspi_radio)
        self.pay_pickup_radio.toggled.connect(self._sync_payment_ui)
        self.pay_card_radio.toggled.connect(self._sync_payment_ui)
        self.pay_kaspi_radio.toggled.connect(self._sync_payment_ui)

        pc_layout.addWidget(pay_pickup_box)
        pc_layout.addWidget(pay_card_box)
        pc_layout.addWidget(pay_kaspi_box)
        left_col.addWidget(pay_card)
        left_col.addStretch(1)

        # --- RIGHT COLUMN: Order Summary ---
        summary_card = QFrame()
        summary_card.setObjectName("surfaceCard")
        summary_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        sc_layout = QVBoxLayout(summary_card)
        sc_layout.setContentsMargins(24, 22, 24, 22)
        sc_layout.setSpacing(12)

        self.sum_title = QLabel(t("checkout_summary_title"))
        self.sum_title.setObjectName("sectionTitle")
        sc_layout.addWidget(self.sum_title)

        def make_summary_row(key: str, value_obj: QLabel) -> tuple[QLabel, QHBoxLayout]:
            row = QHBoxLayout()
            lbl = QLabel(t(key))
            lbl.setObjectName("mutedText")
            row.addWidget(lbl)
            row.addStretch(1)
            row.addWidget(value_obj)
            return lbl, row

        self.sum_stores_val = QLabel("0")
        self.sum_original_lbl = QLabel("0 ₸")
        self.sum_savings_lbl = QLabel("0 ₸")
        self.sum_savings_lbl.setObjectName("savingsText")
        self.sum_delivery_lbl = QLabel(t("checkout_free"))
        self.sum_total_lbl = QLabel("0 ₸")
        self.sum_total_lbl.setObjectName("priceLabel")

        self.lbl_sum_stores, r_st = make_summary_row("checkout_stores_count", self.sum_stores_val)
        self.lbl_sum_orig, r_orig = make_summary_row("checkout_original_price", self.sum_original_lbl)
        self.lbl_sum_sav, r_sav = make_summary_row("checkout_savings", self.sum_savings_lbl)
        self.lbl_sum_deliv, r_del = make_summary_row("checkout_delivery_fee", self.sum_delivery_lbl)
        sc_layout.addLayout(r_st)
        sc_layout.addLayout(r_orig)
        sc_layout.addLayout(r_sav)
        sc_layout.addLayout(r_del)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        sc_layout.addWidget(divider)

        total_row = QHBoxLayout()
        self.total_lbl = QLabel(t("checkout_total"))
        self.total_lbl.setObjectName("productTitle")
        total_row.addWidget(self.total_lbl)
        total_row.addStretch(1)
        total_row.addWidget(self.sum_total_lbl)
        sc_layout.addLayout(total_row)

        self.auth_notice = QLabel()
        self.auth_notice.setObjectName("sellerBookingHint")
        self.auth_notice.setWordWrap(True)
        sc_layout.addWidget(self.auth_notice)

        self.guest_login_btn = QPushButton(t("checkout_guest_login"))
        self.guest_login_btn.setProperty("variant", "primary")
        self.guest_login_btn.clicked.connect(lambda: self.on_request_buyer_auth("login"))
        sc_layout.addWidget(self.guest_login_btn)

        self.guest_register_btn = QPushButton(t("checkout_guest_register"))
        self.guest_register_btn.clicked.connect(lambda: self.on_request_buyer_auth("register"))
        sc_layout.addWidget(self.guest_register_btn)

        self.confirm_btn = QPushButton(t("checkout_confirm_btn"))
        self.confirm_btn.setProperty("variant", "primary")
        self.confirm_btn.clicked.connect(self._submit_order)
        sc_layout.addWidget(self.confirm_btn)

        self.note_lbl = QLabel(t("checkout_note"))
        self.note_lbl.setObjectName("mutedText")
        self.note_lbl.setWordWrap(True)
        sc_layout.addWidget(self.note_lbl)
        sc_layout.addStretch(1)

        cols.addLayout(left_col, stretch=13)
        cols.addWidget(summary_card, stretch=9, alignment=Qt.AlignmentFlag.AlignTop)
        root.addWidget(self.checkout_body)
        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        wrap.addStretch(1)
        wrap.addWidget(inner, stretch=100)
        wrap.addStretch(1)
        scroll.setWidget(page)

        self.render_cart()

    def retranslate_ui(self) -> None:
        self.back_btn.setText(t("back_to_catalog"))
        self.page_title.setText(t("checkout_title"))
        self.stepper.retranslate_ui()
        self.empty_title.setText(t("checkout_empty_title"))
        self.empty_sub.setText(t("checkout_empty_sub"))
        self.go_cat_btn.setText(t("checkout_go_catalog"))
        self.items_step.setText(t("checkout_step_items"))
        self.clear_cart_btn.setText(t("checkout_clear_cart"))
        self.fc_step.setText(t("checkout_step_fulfill"))
        self.pickup_radio.setText(t("checkout_pickup_opt"))
        self.po_sub.setText(t("checkout_pickup_sub"))
        self.delivery_radio.setText(t("checkout_delivery_opt"))
        self.do_sub.setText(t("checkout_delivery_sub"))
        self.pa_title.setText(t("checkout_pickup_title"))
        self.pa_note.setText(t("checkout_pickup_note"))
        self.lbl_deliv_addr.setText(t("checkout_delivery_addr"))
        self.delivery_address_input.setPlaceholderText(t("checkout_delivery_addr_ph"))
        self.lbl_deliv_phone.setText(t("checkout_delivery_phone"))
        self.delivery_phone_input.setPlaceholderText(t("checkout_delivery_phone_ph"))
        self.pc_step.setText(t("checkout_step_payment"))
        self.pay_pickup_radio.setText(t("checkout_pay_pickup"))
        self.pp_sub.setText(t("checkout_pay_pickup_sub"))
        self.pay_card_radio.setText(t("checkout_pay_card"))
        self.pcard_sub.setText(t("checkout_pay_card_sub"))
        self.sandbox_notice_lbl.setText(t("checkout_sandbox_notice"))
        self.lbl_card_num.setText(t("checkout_card_number"))
        self.lbl_card_exp.setText(t("checkout_card_expiry"))
        self.lbl_card_cvc.setText(t("checkout_card_cvc"))
        self.fill_test_card_btn.setText(t("checkout_fill_test_card"))
        self.pay_kaspi_radio.setText(t("checkout_pay_kaspi"))
        self.pk_sub.setText(t("checkout_pay_kaspi_sub"))
        self.kaspi_notice.setText(t("checkout_kaspi_notice"))
        self.sum_title.setText(t("checkout_summary_title"))
        self.lbl_sum_stores.setText(t("checkout_stores_count"))
        self.lbl_sum_orig.setText(t("checkout_original_price"))
        self.lbl_sum_sav.setText(t("checkout_savings"))
        self.lbl_sum_deliv.setText(t("checkout_delivery_fee"))
        self.total_lbl.setText(t("checkout_total"))
        self.confirm_btn.setText(t("checkout_confirm_btn"))
        self.guest_register_btn.setText(t("checkout_guest_register"))
        self.note_lbl.setText(t("checkout_note"))
        self.footer.retranslate_ui()
        self.render_cart()

    def prefill_from_profile(self) -> None:
        user = self.api.user
        if not user:
            return
        if not self.delivery_address_input.text().strip() and user.get("default_delivery_address"):
            self.delivery_address_input.setText(user["default_delivery_address"])
        if not self.delivery_phone_input.text().strip() and user.get("phone"):
            self.delivery_phone_input.setText(user["phone"])

    def _fill_test_card(self) -> None:
        self.card_number_input.setText("4242 4242 4242 4242")
        self.card_expiry_input.setText("12/29")
        self.card_cvc_input.setText("123")

    def item_count(self) -> int:
        return len(self.cart_items)

    def _grouped_by_store(self) -> OrderedDict[str, list[CartItem]]:
        groups: OrderedDict[str, list[CartItem]] = OrderedDict()
        for item in self.cart_items:
            groups.setdefault(item.store_id, []).append(item)
        return groups

    def add_batch(self, batch: dict[str, Any], quantity: Decimal | None = None) -> tuple[bool, str]:
        incoming = cart_item_from_batch(batch, quantity=quantity)
        for existing in self.cart_items:
            if existing.batch_id == incoming.batch_id:
                new_qty = existing.quantity + incoming.quantity
                if existing.available > 0 and new_qty > existing.available:
                    new_qty = existing.available
                existing.quantity = new_qty
                self.render_cart()
                self.on_cart_changed()
                return True, t(
                    "cart_item_updated",
                    name=existing.name,
                    qty=format_quantity(existing.quantity),
                    unit=unit_label(existing.unit),
                )

        self.cart_items.append(incoming)
        self.render_cart()
        self.on_cart_changed()
        return True, t("cart_item_added", name=incoming.name)

    def clear_cart(self) -> None:
        self.cart_items.clear()
        self.feedback.clear()
        self.render_cart()
        self.on_cart_changed()

    def _remove_item(self, batch_id: str) -> None:
        self.cart_items = [item for item in self.cart_items if item.batch_id != batch_id]
        self.render_cart()
        self.on_cart_changed()

    def _update_item_qty(self, batch_id: str, value: float) -> None:
        for item in self.cart_items:
            if item.batch_id == batch_id:
                item.quantity = to_decimal(f"{value:.3f}")
                break
        self._update_summary()

    def _sync_fulfillment_ui(self) -> None:
        is_pickup = self.pickup_radio.isChecked()
        self.pickup_address_box.setVisible(is_pickup)
        self.delivery_address_box.setVisible(not is_pickup)
        if not is_pickup:
            self.prefill_from_profile()
        self.render_cart()

    def _sync_payment_ui(self) -> None:
        self.card_fields_box.setVisible(self.pay_card_radio.isChecked())
        self.kaspi_notice.setVisible(self.pay_kaspi_radio.isChecked())

    def _clear_items_layout(self) -> None:
        while self.items_list_layout.count():
            item = self.items_list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def render_cart(self) -> None:
        has_items = len(self.cart_items) > 0
        self.empty_card.setVisible(not has_items)
        self.checkout_body.setVisible(has_items)
        self._clear_items_layout()

        if not has_items:
            return

        self.prefill_from_profile()
        groups = self._grouped_by_store()
        fulfillment = "pickup" if self.pickup_radio.isChecked() else "delivery"

        pickup_lines = []
        for store_id, items in groups.items():
            ref = items[0]
            venue_lbl = store_type_label(ref.store_type)
            pickup_lines.append(f"• {ref.store_name} ({venue_lbl}) — {ref.store_city}, {ref.store_address}")

            group_box = QFrame()
            group_box.setObjectName("cartStoreGroup")
            gl = QVBoxLayout(group_box)
            gl.setContentsMargins(14, 12, 14, 12)
            gl.setSpacing(8)

            g_head = QHBoxLayout()
            g_title = QLabel(f"{ref.store_name}")
            g_title.setStyleSheet("font-weight: 700; font-size: 15px;")
            g_badge = QLabel(venue_lbl)
            g_badge.setObjectName("venueBadge")
            g_addr = QLabel(f"{ref.store_city}, {ref.store_address}")
            g_addr.setObjectName("mutedText")
            g_head.addWidget(g_title)
            g_head.addWidget(g_badge)
            g_head.addStretch(1)
            g_head.addWidget(g_addr)
            gl.addLayout(g_head)

            store_sub = Decimal("0.00")
            for item in items:
                store_sub += item.discount_price * item.quantity
                row_card = QFrame()
                row_card.setObjectName("optionCard")
                rl = QHBoxLayout(row_card)
                rl.setContentsMargins(10, 8, 10, 8)
                rl.setSpacing(10)

                thumb = RemoteImageWidget(
                    self.api,
                    item.image_url,
                    height=52,
                    radius=8.0,
                    top_only=False,
                    placeholder_text="",
                )
                thumb.setFixedWidth(68)
                rl.addWidget(thumb)

                info = QVBoxLayout()
                info.setSpacing(2)
                name_lbl = QLabel(item.name)
                name_lbl.setStyleSheet("font-weight: 700;")
                name_lbl.setWordWrap(True)
                sub_lbl = QLabel(
                    f"{format_money(item.discount_price, item.currency)} / {unit_label(item.unit)} · "
                    f"{t('card_stock', qty=format_quantity(item.available), unit=unit_label(item.unit))}"
                )
                sub_lbl.setObjectName("mutedText")
                info.addWidget(name_lbl)
                info.addWidget(sub_lbl)
                rl.addLayout(info, stretch=1)

                spin = QDoubleSpinBox()
                spin.setDecimals(3)
                spin.setMinimum(0.001)
                spin.setMaximum(max(float(item.available), 0.001))
                spin.setSingleStep(1.0 if item.unit != "kg" else 0.5)
                spin.setValue(float(item.quantity))
                spin.setMaximumWidth(100)
                spin.valueChanged.connect(lambda val, bid=item.batch_id: self._update_item_qty(bid, val))
                rl.addWidget(spin)

                remove_btn = QPushButton(t("delete"))
                remove_btn.setProperty("variant", "link")
                remove_btn.clicked.connect(lambda _=False, bid=item.batch_id: self._remove_item(bid))
                rl.addWidget(remove_btn)
                gl.addWidget(row_card)

            fee = compute_store_delivery_fee(fulfillment, store_sub)
            fee_str = t("checkout_free") if fee == 0 else format_money(fee, ref.currency)
            sub_footer = QLabel(t("checkout_store_subtotal", subtotal=format_money(store_sub, ref.currency), fee=fee_str))
            sub_footer.setObjectName("mutedText")
            sub_footer.setAlignment(Qt.AlignmentFlag.AlignRight)
            gl.addWidget(sub_footer)

            self.items_list_layout.addWidget(group_box)

        self.pickup_addrs_label.setText("\n".join(pickup_lines))
        self._sync_auth_controls()
        self._update_summary()

    def _sync_auth_controls(self) -> None:
        user = self.api.user
        role = user.get("role") if user else None
        is_buyer = role == "buyer" and bool(self.api.token)
        is_seller = role == "seller"

        self.confirm_btn.setVisible(is_buyer)
        if is_buyer:
            self.confirm_btn.setText(t("checkout_confirm_btn"))
            self.auth_notice.setVisible(False)
            self.guest_login_btn.setVisible(False)
            self.guest_register_btn.setVisible(False)
        elif is_seller:
            self.auth_notice.setText(t("checkout_seller_notice"))
            self.auth_notice.setVisible(True)
            self.guest_login_btn.setText(t("card_switch_buyer"))
            self.guest_login_btn.setVisible(True)
            self.guest_register_btn.setVisible(True)
        else:
            self.auth_notice.setText(t("checkout_guest_notice"))
            self.auth_notice.setVisible(True)
            self.guest_login_btn.setText(t("checkout_guest_login"))
            self.guest_login_btn.setVisible(True)
            self.guest_register_btn.setVisible(True)

    def _update_summary(self) -> None:
        groups = self._grouped_by_store()
        fulfillment = "pickup" if self.pickup_radio.isChecked() else "delivery"
        orig_total = Decimal("0.00")
        disc_total = Decimal("0.00")
        total_delivery = Decimal("0.00")
        currency = self.cart_items[0].currency if self.cart_items else "KZT"

        for items in groups.values():
            store_disc = Decimal("0.00")
            for item in items:
                orig_total += item.regular_price * item.quantity
                store_disc += item.discount_price * item.quantity
            disc_total += store_disc
            total_delivery += compute_store_delivery_fee(fulfillment, store_disc)

        savings = max(Decimal("0.00"), orig_total - disc_total)
        grand_total = disc_total + total_delivery

        self.sum_stores_val.setText(str(len(groups)))
        self.sum_original_lbl.setText(format_money(orig_total, currency))
        self.sum_savings_lbl.setText(f"−{format_money(savings, currency)}" if savings > 0 else "0 ₸")
        self.sum_delivery_lbl.setText(
            t("checkout_free") if total_delivery == 0 else format_money(total_delivery, currency)
        )
        self.sum_total_lbl.setText(format_money(grand_total, currency))

    def _submit_order(self) -> None:
        if not self.cart_items:
            return
        if not self.api.user or self.api.user.get("role") != "buyer" or not self.api.token:
            self._sync_auth_controls()
            return

        fulfillment = "pickup" if self.pickup_radio.isChecked() else "delivery"
        delivery_addr = self.delivery_address_input.text().strip() if fulfillment == "delivery" else None
        delivery_phone = self.delivery_phone_input.text().strip() or None
        if fulfillment == "delivery" and not delivery_addr:
            self.feedback.set_message(t("checkout_err_address"), "error")
            self.delivery_address_input.setFocus()
            return

        sandbox_card: dict[str, str] | None = None
        if self.pay_card_radio.isChecked():
            payment_method = "card_sandbox"
            c_num = self.card_number_input.text().strip()
            c_exp = self.card_expiry_input.text().strip()
            c_cvc = self.card_cvc_input.text().strip()
            if not c_num or not c_exp or not c_cvc:
                self.feedback.set_message(t("checkout_err_card"), "error")
                self.card_number_input.setFocus()
                return
            sandbox_card = {
                "card_number": c_num,
                "card_expiry": c_exp,
                "card_cvc": c_cvc,
            }
        elif self.pay_kaspi_radio.isChecked():
            payment_method = "kaspi_qr_sandbox"
        else:
            payment_method = "pay_on_pickup"

        items_payload = [
            {"batch_id": item.batch_id, "quantity": format_decimal_api(item.quantity, places=3)}
            for item in self.cart_items
        ]

        self.confirm_btn.setDisabled(True)
        self.feedback.set_message(t("checkout_submitting"), "")
        try:
            result = self.api.checkout_cart(
                items=items_payload,
                fulfillment_method=fulfillment,
                delivery_address=delivery_addr,
                delivery_phone=delivery_phone,
                payment_method=payment_method,
                sandbox_card=sandbox_card,
            )
        except ApiError as exc:
            self.confirm_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return

        self.confirm_btn.setDisabled(False)
        self.cart_items.clear()
        self.feedback.clear()
        self.render_cart()
        self.on_cart_changed()
        self.on_order_confirmed(result)


class OrderConfirmationView(QWidget):
    """Multi-order confirmation screen showing ALL created orders with OB-codes, QR matrices, payment status & errors."""

    def __init__(
        self,
        *,
        on_back_to_catalog: Callable[[], None],
        on_open_orders: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.on_back_to_catalog = on_back_to_catalog
        self.on_open_orders = on_open_orders
        self.last_result: dict[str, Any] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        page = QWidget()
        wrap = QHBoxLayout(page)
        wrap.setContentsMargins(32, 24, 32, 24)
        wrap.setAlignment(Qt.AlignmentFlag.AlignTop)

        inner = QWidget()
        inner.setMaximumWidth(1000)
        root = QVBoxLayout(inner)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)

        self.stepper = StepperBar(active_step=3)
        root.addWidget(self.stepper)

        banner = QFrame()
        banner.setObjectName("aiPanel")
        b_layout = QHBoxLayout(banner)
        b_layout.setContentsMargins(22, 18, 22, 18)
        b_layout.setSpacing(14)
        b_layout.addWidget(FormSymbol("✓"))
        b_col = QVBoxLayout()
        b_col.setSpacing(3)
        self.b_title = QLabel(t("confirm_title"))
        self.b_title.setObjectName("pageTitle")
        self.b_sub = QLabel()
        self.b_sub.setObjectName("mutedText")
        b_col.addWidget(self.b_title)
        b_col.addWidget(self.b_sub)
        b_layout.addLayout(b_col, stretch=1)
        root.addWidget(banner)

        self.errors_banner = FeedbackBanner()
        root.addWidget(self.errors_banner)

        self.orders_list_layout = QVBoxLayout()
        self.orders_list_layout.setSpacing(14)
        root.addLayout(self.orders_list_layout)

        # Next steps box
        steps_box = QFrame()
        steps_box.setObjectName("storeSummary")
        sb_layout = QVBoxLayout(steps_box)
        sb_layout.setContentsMargins(16, 12, 16, 12)
        sb_layout.setSpacing(4)
        self.sb_title = QLabel(t("confirm_steps_title"))
        self.sb_title.setObjectName("unitBadge")
        self.sb_steps = QLabel(t("confirm_steps_body"))
        self.sb_steps.setObjectName("mutedText")
        self.sb_steps.setWordWrap(True)
        sb_layout.addWidget(self.sb_title)
        sb_layout.addWidget(self.sb_steps)
        root.addWidget(steps_box)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.back_cat_btn = QPushButton(t("back_to_catalog").replace("← ", ""))
        self.back_cat_btn.setProperty("variant", "primary")
        self.back_cat_btn.clicked.connect(self.on_back_to_catalog)
        actions.addWidget(self.back_cat_btn)

        self.view_orders_btn: QPushButton | None = None
        if self.on_open_orders is not None:
            self.view_orders_btn = QPushButton(t("confirm_view_orders"))
            self.view_orders_btn.clicked.connect(self.on_open_orders)
            actions.addWidget(self.view_orders_btn)

        actions.addStretch(1)
        root.addLayout(actions)
        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        wrap.addStretch(1)
        wrap.addWidget(inner, stretch=100)
        wrap.addStretch(1)
        scroll.setWidget(page)

    def retranslate_ui(self) -> None:
        self.stepper.retranslate_ui()
        self.b_title.setText(t("confirm_title"))
        self.sb_title.setText(t("confirm_steps_title"))
        self.sb_steps.setText(t("confirm_steps_body"))
        self.back_cat_btn.setText(t("checkout_go_catalog"))
        if self.view_orders_btn is not None:
            self.view_orders_btn.setText(t("confirm_view_orders"))
        self.footer.retranslate_ui()
        if self.last_result is not None:
            self.set_checkout_result(self.last_result)

    def _clear_cards(self) -> None:
        while self.orders_list_layout.count():
            item = self.orders_list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def set_order(self, order: dict[str, Any]) -> None:
        """Backward-compatible helper for single-order responses."""
        self.set_checkout_result(
            {
                "orders": [order],
                "errors": [],
                "grand_total": order.get("total_amount", "0"),
                "total_delivery_fee": order.get("delivery_fee", "0"),
                "currency": order.get("currency", "KZT"),
            }
        )

    def set_checkout_result(self, result: dict[str, Any]) -> None:
        self.last_result = result
        self._clear_cards()

        orders = result.get("orders") or []
        errors = result.get("errors") or []
        currency = result.get("currency", "KZT")
        grand_total = result.get("grand_total", "0")

        self.b_sub.setText(
            t("confirm_subtitle", count=len(orders), total=format_money(grand_total, currency))
        )

        if errors:
            err_lines = [
                f"• {e.get('store_name') or 'Store'}: {e.get('detail', '')}"
                for e in errors
            ]
            self.errors_banner.set_message(
                t("confirm_partial_errors") + "\n" + "\n".join(err_lines),
                "error",
            )
        else:
            self.errors_banner.clear()

        for order in orders:
            card = QFrame()
            card.setObjectName("surfaceCard")
            c_layout = QHBoxLayout(card)
            c_layout.setContentsMargins(22, 18, 22, 18)
            c_layout.setSpacing(22)

            pickup_code = order.get("pickup_code") or f"OB-{str(order['id'])[:8].upper()}"
            status = order.get("status", "reserved")
            pay_status = order.get("payment_status", "unpaid")
            pay_method = order.get("payment_method", "pay_on_pickup")
            cur = order.get("currency", currency)

            qr_col = QVBoxLayout()
            qr_col.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
            qr_col.setSpacing(8)
            qr = PickupCodeWidget(pickup_code)
            code_lbl = QLabel(pickup_code)
            code_lbl.setObjectName("pickupCodeLabel")
            code_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

            st_pill = QLabel(order_status_label(status))
            st_pill.setObjectName("statusPill")
            st_pill.setProperty("orderStatus", status)
            repolish(st_pill)

            pay_pill = QLabel(payment_status_label(pay_status))
            pay_pill.setObjectName("paymentPill")
            pay_pill.setProperty("payStatus", pay_status)
            repolish(pay_pill)

            qr_col.addWidget(qr, alignment=Qt.AlignmentFlag.AlignCenter)
            qr_col.addWidget(code_lbl)
            qr_col.addWidget(st_pill, alignment=Qt.AlignmentFlag.AlignCenter)
            qr_col.addWidget(pay_pill, alignment=Qt.AlignmentFlag.AlignCenter)
            c_layout.addLayout(qr_col)

            details_col = QVBoxLayout()
            details_col.setSpacing(7)

            store = order.get("store") or {}
            store_name = store.get("name") or order.get("store_name") or ""
            store_city = store.get("city") or order.get("store_city") or ""
            store_addr = store.get("address") or order.get("store_address") or ""
            venue = store_type_label(store.get("store_type")) if store.get("store_type") else ""

            s_lbl = QLabel(f"{store_name} ({venue})" if venue else store_name)
            s_lbl.setObjectName("sectionTitle")
            s_lbl.setWordWrap(True)
            details_col.addWidget(s_lbl)

            if order.get("fulfillment_method") == "delivery":
                addr_text = (
                    f"{fulfillment_label('delivery')}: {order.get('delivery_address', '')}"
                    + (f" ({order['delivery_phone']})" if order.get("delivery_phone") else "")
                    + f"\n{store_city}, {store_addr}"
                )
            else:
                addr_text = f"{fulfillment_label('pickup')}: {store_city}, {store_addr}"
            a_lbl = QLabel(addr_text)
            a_lbl.setWordWrap(True)
            details_col.addWidget(a_lbl)

            pay_text = t(
                "confirm_payment_line",
                method=payment_method_label(pay_method),
                status=payment_status_label(pay_status),
            )
            if order.get("payment_reference"):
                pay_text += f" · {t('confirm_payment_ref', ref=order['payment_reference'])}"
            p_lbl = QLabel(pay_text)
            p_lbl.setObjectName("mutedText")
            p_lbl.setWordWrap(True)
            details_col.addWidget(p_lbl)

            lines = [
                f"• {it['product_name']} × {format_quantity(it['quantity'])} {unit_label(it['unit'])} — {format_money(it['line_total'], cur)}"
                for it in order.get("items", [])
            ]
            items_lbl = QLabel("\n".join(lines))
            items_lbl.setWordWrap(True)
            details_col.addWidget(items_lbl)

            delivery_fee = to_decimal(order.get("delivery_fee", "0"))
            if delivery_fee > 0:
                df_lbl = QLabel(t("confirm_delivery_fee", fee=format_money(delivery_fee, cur)))
                df_lbl.setObjectName("mutedText")
                details_col.addWidget(df_lbl)

            tot_lbl = QLabel(f"{t('checkout_total')} {format_money(order['total_amount'], cur)}")
            tot_lbl.setObjectName("priceLabel")
            details_col.addWidget(tot_lbl)

            savings = to_decimal(order.get("savings_amount", "0"))
            if savings > 0:
                sav_lbl = QLabel(f"{t('checkout_savings')} {format_money(savings, cur)}")
                sav_lbl.setObjectName("savingsText")
                details_col.addWidget(sav_lbl)

            details_col.addStretch(1)
            c_layout.addLayout(details_col, stretch=1)
            self.orders_list_layout.addWidget(card)
