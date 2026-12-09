from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .dialogs import BookingAttempt, BookingDraft
from .formatting import (
    discount_percent,
    format_datetime,
    format_expiry_countdown,
    format_money,
    format_quantity,
    store_type_label,
    to_decimal,
    unit_label,
)
from .i18n import STORE_TYPE_KEYS, get_lang, sort_options, t, unit_options
from .widgets import FeedbackBanner, HeroImageWidget, RemoteImageWidget, SiteFooter, repolish


PAGE_SIZE = 24


class ProductCard(QFrame):
    """Single offer card with real photo cover, venue badge, expiry pill, favorite, detail & WSM compare."""

    def __init__(
        self,
        api: ObalApiClient,
        batch: dict[str, Any],
        *,
        user: dict[str, Any] | None,
        is_favorite: bool,
        in_compare: bool,
        on_book: Callable[[dict[str, Any]], None],
        on_switch_to_buyer: Callable[[BookingDraft], None],
        on_open_detail: Callable[[dict[str, Any]], None],
        on_toggle_favorite: Callable[[str], None],
        on_toggle_compare: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("productCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(420)
        self.batch = batch
        batch_id = str(batch["batch_id"])

        product = batch["product"]
        store = batch["store"]
        unit_text = unit_label(product["unit"])
        venue_text = store_type_label(store.get("store_type"))
        pct = discount_percent(batch["regular_price"], batch["discount_price"])
        currency = batch.get("currency", "KZT")

        draft = BookingDraft(
            batch_id=batch_id,
            name=product["name"],
            unit=product["unit"],
            available=to_decimal(batch["quantity_available"]),
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Cover photo (rounded top corners, cached QPixmap)
        cover = RemoteImageWidget(
            api,
            product.get("image_url"),
            height=162,
            radius=15.0,
            top_only=True,
            placeholder_text=venue_text,
        )
        outer.addWidget(cover)

        # Compact metadata strip under cover
        header = QFrame()
        header.setObjectName("productCardHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 7, 12, 7)
        header_layout.setSpacing(6)

        venue_badge = QLabel(venue_text)
        venue_badge.setObjectName("venueBadge")
        header_layout.addWidget(venue_badge)

        if product.get("category_name"):
            cat_badge = QLabel(product["category_name"])
            cat_badge.setObjectName("categoryBadge")
            header_layout.addWidget(cat_badge)

        header_layout.addStretch(1)

        if pct > 0:
            disc_badge = QLabel(f"−{pct}%")
            disc_badge.setObjectName("discountBadge")
            header_layout.addWidget(disc_badge)

        role = user.get("role") if user else None
        self.fav_button: QPushButton | None = None
        if role == "buyer":
            fav_btn = QPushButton("★" if is_favorite else "☆")
            fav_btn.setObjectName("favButton")
            fav_btn.setProperty("saved", "true" if is_favorite else "false")
            fav_btn.setToolTip(t("card_fav_rem_tip") if is_favorite else t("card_fav_add_tip"))
            repolish(fav_btn)
            fav_btn.clicked.connect(lambda _=False, bid=batch_id: on_toggle_favorite(bid))
            header_layout.addWidget(fav_btn)
            self.fav_button = fav_btn

        outer.addWidget(header)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(16, 12, 16, 16)
        body_layout.setSpacing(6)

        title = QLabel(product["name"])
        title.setObjectName("productTitle")
        title.setWordWrap(True)
        body_layout.addWidget(title)

        if product.get("description"):
            desc = QLabel(product["description"])
            desc.setObjectName("mutedText")
            desc.setWordWrap(True)
            desc.setMaximumHeight(40)
            body_layout.addWidget(desc)

        meta = QLabel(f"{store['name']} · {store['city']}")
        meta.setObjectName("mutedText")
        meta.setWordWrap(True)
        body_layout.addWidget(meta)

        price_row = QHBoxLayout()
        price_row.setContentsMargins(0, 4, 0, 2)
        price_row.setSpacing(8)
        price_label = QLabel(format_money(batch["discount_price"], currency))
        price_label.setObjectName("priceLabel")
        price_row.addWidget(price_label)
        if to_decimal(batch["regular_price"]) > to_decimal(batch["discount_price"]):
            old_price = QLabel(format_money(batch["regular_price"], currency))
            old_price.setObjectName("oldPriceLabel")
            price_row.addWidget(old_price)
        price_row.addStretch(1)
        body_layout.addLayout(price_row)

        # Stock + Expiry countdown pill
        info_row = QHBoxLayout()
        info_row.setSpacing(6)
        stock_label = QLabel(t("card_stock", qty=format_quantity(batch["quantity_available"]), unit=unit_text))
        stock_label.setObjectName("mutedText")
        info_row.addWidget(stock_label)
        info_row.addStretch(1)

        countdown_text, urgency = format_expiry_countdown(batch["expires_at"])
        exp_pill = QLabel(f"⏱ {countdown_text}")
        exp_pill.setObjectName("expiryPill")
        exp_pill.setProperty("urgency", urgency)
        exp_pill.setToolTip(t("card_expires", dt=format_datetime(batch["expires_at"])))
        repolish(exp_pill)
        info_row.addWidget(exp_pill)
        body_layout.addLayout(info_row)

        body_layout.addStretch(1)

        if role == "seller":
            hint = QLabel(t("card_seller_hint"))
            hint.setObjectName("sellerBookingHint")
            hint.setWordWrap(True)
            body_layout.addWidget(hint)

            self.action_button = QPushButton(t("card_switch_buyer"))
            self.action_button.clicked.connect(lambda: on_switch_to_buyer(draft))
            body_layout.addWidget(self.action_button)
        else:
            self.action_button = QPushButton(t("card_add_cart"))
            self.action_button.setProperty("variant", "primary")
            self.action_button.clicked.connect(lambda _=False, b=batch: on_book(b))
            body_layout.addWidget(self.action_button)

        secondary_row = QHBoxLayout()
        secondary_row.setSpacing(8)
        self.detail_button = QPushButton(t("card_details"))
        self.detail_button.setObjectName("cardSecondaryBtn")
        self.detail_button.clicked.connect(lambda _=False, b=batch: on_open_detail(b))

        self.compare_button = QPushButton(t("card_in_compare") if in_compare else t("card_compare"))
        self.compare_button.setObjectName("cardSecondaryBtn")
        self.compare_button.setProperty("selected", "true" if in_compare else "false")
        repolish(self.compare_button)
        self.compare_button.clicked.connect(lambda _=False, bid=batch_id: on_toggle_compare(bid))

        secondary_row.addWidget(self.detail_button, stretch=1)
        secondary_row.addWidget(self.compare_button, stretch=1)
        body_layout.addLayout(secondary_row)

        outer.addWidget(body)


class CatalogView(QWidget):
    """Editorial hero + always-visible AI block + venue chips + category/filters + catalog grid."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_book: Callable[[dict[str, Any]], None],
        on_switch_to_buyer: Callable[[BookingDraft], None],
        on_retry_pending: Callable[[], None],
        on_open_seller: Callable[[], None],
        on_open_detail: Callable[[dict[str, Any]], None],
        on_open_compare: Callable[[list[str]], None],
        on_toggle_favorite: Callable[[str], bool],
        on_open_assistant: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_book = on_book
        self.on_switch_to_buyer = on_switch_to_buyer
        self.on_retry_pending = on_retry_pending
        self.on_open_seller = on_open_seller
        self.on_open_detail = on_open_detail
        self.on_open_compare = on_open_compare
        self.on_toggle_favorite = on_toggle_favorite
        self.on_open_assistant = on_open_assistant

        self.batches: list[dict[str, Any]] = []
        self.categories: list[dict[str, Any]] = []
        self.favorite_ids: set[str] = set()
        self.compare_ids: list[str] = []
        self.favorites_only = False
        self.selected_store_type: str | None = None
        self.selected_category_slug: str | None = None
        self.category_chips: dict[str | None, QPushButton] = {}
        self.offset = 0
        self.current_query = ""
        self._last_columns = 3
        self.last_ai_response: dict[str, Any] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        outer.addWidget(self.scroll)

        page = QWidget()
        page_wrap = QHBoxLayout(page)
        page_wrap.setContentsMargins(32, 24, 32, 24)

        inner = QWidget()
        inner.setMaximumWidth(1160)
        root = QVBoxLayout(inner)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(22)

        # --- HERO BANNER ---
        hero = QFrame()
        hero.setObjectName("heroCard")
        hero.setMinimumHeight(340)
        hero.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(0, 0, 0, 0)
        hero_layout.setSpacing(0)

        hero_copy = QWidget()
        copy_layout = QVBoxLayout(hero_copy)
        copy_layout.setContentsMargins(42, 40, 34, 40)
        copy_layout.setSpacing(14)

        eyebrow_row = QHBoxLayout()
        eyebrow_row.setSpacing(8)
        dot = QLabel()
        dot.setObjectName("eyebrowDot")
        dot.setFixedSize(8, 8)
        self.eyebrow_lbl = QLabel(t("hero_eyebrow"))
        self.eyebrow_lbl.setObjectName("eyebrowLabel")
        eyebrow_row.addWidget(dot)
        eyebrow_row.addWidget(self.eyebrow_lbl)
        eyebrow_row.addStretch(1)
        copy_layout.addLayout(eyebrow_row)

        self.hero_title = QLabel(t("hero_title_html"))
        self.hero_title.setObjectName("heroTitle")
        self.hero_title.setTextFormat(Qt.TextFormat.RichText)
        self.hero_title.setWordWrap(True)
        self.hero_title.setMinimumHeight(102)
        copy_layout.addWidget(self.hero_title)

        self.hero_desc = QLabel(t("hero_desc"))
        self.hero_desc.setObjectName("heroDescription")
        self.hero_desc.setWordWrap(True)
        copy_layout.addWidget(self.hero_desc)

        hero_actions = QHBoxLayout()
        hero_actions.setSpacing(10)
        self.browse_btn = QPushButton(t("hero_browse"))
        self.browse_btn.setProperty("variant", "primary")
        self.browse_btn.clicked.connect(self._scroll_to_offers)
        hero_actions.addWidget(self.browse_btn)

        self.hero_ai_btn = QPushButton(t("hero_ai_btn"))
        self.hero_ai_btn.setObjectName("aiNavButton")
        if self.on_open_assistant is not None:
            self.hero_ai_btn.clicked.connect(self.on_open_assistant)
        hero_actions.addWidget(self.hero_ai_btn)

        self.add_batch_btn = QPushButton(t("hero_add_batch"))
        self.add_batch_btn.setProperty("variant", "link")
        self.add_batch_btn.clicked.connect(self.on_open_seller)
        hero_actions.addWidget(self.add_batch_btn)

        hero_actions.addStretch(1)
        copy_layout.addSpacing(4)
        copy_layout.addLayout(hero_actions)
        copy_layout.addStretch(1)

        self.hero_image = HeroImageWidget()
        hero_layout.addWidget(hero_copy, stretch=10)
        hero_layout.addWidget(self.hero_image, stretch=11)
        root.addWidget(hero)

        # --- ALWAYS-VISIBLE AI PANEL ---
        self.ai_panel = QFrame()
        self.ai_panel.setObjectName("aiPanel")
        ai_layout = QVBoxLayout(self.ai_panel)
        ai_layout.setContentsMargins(18, 16, 18, 16)
        ai_layout.setSpacing(10)

        ai_header = QHBoxLayout()
        ai_title_col = QVBoxLayout()
        ai_title_col.setSpacing(2)
        self.ai_title_label = QLabel(t("ai_panel_title_highlights"))
        self.ai_title_label.setObjectName("sectionTitle")
        self.ai_meta_label = QLabel()
        self.ai_meta_label.setObjectName("mutedText")
        self.ai_meta_label.setWordWrap(True)
        ai_title_col.addWidget(self.ai_title_label)
        ai_title_col.addWidget(self.ai_meta_label)
        ai_header.addLayout(ai_title_col, stretch=1)

        self.ai_open_btn = QPushButton(t("ai_open_assistant"))
        self.ai_open_btn.setObjectName("aiNavButton")
        if self.on_open_assistant is not None:
            self.ai_open_btn.clicked.connect(self.on_open_assistant)
        ai_header.addWidget(self.ai_open_btn)

        self.ai_refresh_btn = QPushButton(t("refresh"))
        self.ai_refresh_btn.clicked.connect(self.load_ai_recommendations)
        ai_header.addWidget(self.ai_refresh_btn)
        ai_layout.addLayout(ai_header)

        self.ai_feedback = FeedbackBanner()
        ai_layout.addWidget(self.ai_feedback)

        self.ai_cards_grid = QGridLayout()
        self.ai_cards_grid.setSpacing(12)
        ai_layout.addLayout(self.ai_cards_grid)

        root.addWidget(self.ai_panel)

        # --- CATALOG SECTION ---
        self.offers_section = QWidget()
        offers_layout = QVBoxLayout(self.offers_section)
        offers_layout.setContentsMargins(0, 4, 0, 8)
        offers_layout.setSpacing(12)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        self.catalog_title_lbl = QLabel(t("catalog_title"))
        self.catalog_title_lbl.setObjectName("pageTitle")
        self.count_label = QLabel()
        self.count_label.setObjectName("mutedText")
        self.count_label.setVisible(False)
        title_col.addWidget(self.catalog_title_lbl)
        title_col.addWidget(self.count_label)
        top_row.addLayout(title_col)
        top_row.addStretch(1)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("searchInput")
        self.search_input.setPlaceholderText(t("catalog_search_ph"))
        self.search_input.setMaxLength(180)
        self.search_input.setMinimumWidth(220)
        self.search_input.returnPressed.connect(lambda: self.load_catalog(append=False))
        top_row.addWidget(self.search_input)

        self.clear_button = QPushButton("×")
        self.clear_button.setObjectName("iconPillButton")
        self.clear_button.setFixedSize(38, 38)
        self.clear_button.setToolTip(t("catalog_clear_tip"))
        self.clear_button.setVisible(False)
        self.clear_button.clicked.connect(self._clear_search)
        top_row.addWidget(self.clear_button)

        self.search_button = QPushButton(t("catalog_search_btn"))
        self.search_button.setProperty("variant", "dark")
        self.search_button.clicked.connect(lambda: self.load_catalog(append=False))
        top_row.addWidget(self.search_button)

        self.refresh_button = QPushButton(t("refresh"))
        self.refresh_button.clicked.connect(lambda: self.load_catalog(append=False))
        top_row.addWidget(self.refresh_button)
        offers_layout.addLayout(top_row)

        # --- VISUAL CATEGORY CATALOG (Drinks, Bread, Dairy, Meals, Desserts, etc.) ---
        self.category_catalog_box = QFrame()
        self.category_catalog_box.setObjectName("categoryCatalogBox")
        cat_box_layout = QVBoxLayout(self.category_catalog_box)
        cat_box_layout.setContentsMargins(16, 12, 16, 14)
        cat_box_layout.setSpacing(10)

        self.category_catalog_title = QLabel(t("category_catalog_title"))
        self.category_catalog_title.setObjectName("categoryCatalogHeading")
        cat_box_layout.addWidget(self.category_catalog_title)

        self.category_chips_grid = QGridLayout()
        self.category_chips_grid.setSpacing(8)
        cat_box_layout.addLayout(self.category_chips_grid)
        offers_layout.addWidget(self.category_catalog_box)

        # --- VENUE-TYPE FILTER CHIPS ---
        chips_row = QHBoxLayout()
        chips_row.setSpacing(8)
        self.venue_filter_lbl = QLabel(t("venue_filter_label"))
        self.venue_filter_lbl.setObjectName("mutedText")
        chips_row.addWidget(self.venue_filter_lbl)
        self.venue_chips: dict[str | None, QPushButton] = {}
        for key in (None, *STORE_TYPE_KEYS):
            lbl = t("store_type_all") if key is None else store_type_label(key)
            chip = QPushButton(lbl)
            chip.setObjectName("venueChip")
            chip.setProperty("active", "true" if key is None else "false")
            repolish(chip)
            chip.clicked.connect(lambda _=False, st=key: self._select_store_type(st))
            chips_row.addWidget(chip)
            self.venue_chips[key] = chip
        chips_row.addStretch(1)
        offers_layout.addLayout(chips_row)

        # --- FILTER & SORT BAR ---
        filter_bar = QFrame()
        filter_bar.setObjectName("filterBar")
        fb_layout = QHBoxLayout(filter_bar)
        fb_layout.setContentsMargins(14, 10, 14, 10)
        fb_layout.setSpacing(8)

        self.category_combo = QComboBox()
        self.category_combo.addItem(t("catalog_category_all"), None)
        self.category_combo.currentIndexChanged.connect(self._on_category_combo_changed)
        fb_layout.addWidget(self.category_combo)

        self.city_input = QLineEdit()
        self.city_input.setPlaceholderText(t("catalog_city_ph"))
        self.city_input.setMaxLength(120)
        self.city_input.setMaximumWidth(145)
        self.city_input.returnPressed.connect(lambda: self.load_catalog(append=False))
        fb_layout.addWidget(self.city_input)

        self.unit_combo = QComboBox()
        self._populate_unit_combo()
        self.unit_combo.currentIndexChanged.connect(lambda: self.load_catalog(append=False))
        fb_layout.addWidget(self.unit_combo)

        self.max_price_input = QLineEdit()
        self.max_price_input.setPlaceholderText(t("catalog_max_price_ph"))
        self.max_price_input.setMaximumWidth(120)
        self.max_price_input.returnPressed.connect(lambda: self.load_catalog(append=False))
        fb_layout.addWidget(self.max_price_input)

        self.sort_combo = QComboBox()
        self._populate_sort_combo()
        self.sort_combo.currentIndexChanged.connect(lambda: self.load_catalog(append=False))
        fb_layout.addWidget(self.sort_combo)

        self.favorites_filter_btn = QPushButton(t("catalog_favorites_btn"))
        self.favorites_filter_btn.setObjectName("favoritesFilterBtn")
        self.favorites_filter_btn.setProperty("checked", "false")
        self.favorites_filter_btn.setVisible(False)
        self.favorites_filter_btn.clicked.connect(self._toggle_favorites_only)
        fb_layout.addWidget(self.favorites_filter_btn)

        fb_layout.addStretch(1)

        self.apply_filters_btn = QPushButton(t("catalog_filter_btn"))
        self.apply_filters_btn.clicked.connect(lambda: self.load_catalog(append=False))
        fb_layout.addWidget(self.apply_filters_btn)

        self.reset_filters_btn = QPushButton(t("clear"))
        self.reset_filters_btn.setProperty("variant", "link")
        self.reset_filters_btn.clicked.connect(self._reset_filters)
        fb_layout.addWidget(self.reset_filters_btn)
        offers_layout.addWidget(filter_bar)

        # --- WSM COMPARE BAR ---
        self.compare_bar = QFrame()
        self.compare_bar.setObjectName("compareBar")
        cb_layout = QHBoxLayout(self.compare_bar)
        cb_layout.setContentsMargins(16, 10, 16, 10)
        cb_layout.setSpacing(10)
        self.compare_label = QLabel()
        self.compare_label.setObjectName("unitBadge")
        self.compare_run_btn = QPushButton(t("compare_run"))
        self.compare_run_btn.setProperty("variant", "primary")
        self.compare_run_btn.clicked.connect(self._open_wsm_compare)
        self.compare_clear_btn = QPushButton(t("clear"))
        self.compare_clear_btn.clicked.connect(self.clear_compare)
        cb_layout.addWidget(self.compare_label)
        cb_layout.addStretch(1)
        cb_layout.addWidget(self.compare_run_btn)
        cb_layout.addWidget(self.compare_clear_btn)
        self.compare_bar.setVisible(False)
        offers_layout.addWidget(self.compare_bar)

        self.booking_feedback = FeedbackBanner()
        offers_layout.addWidget(self.booking_feedback)

        self.pending_bar = QFrame()
        self.pending_bar.setObjectName("feedbackBanner")
        pending_layout = QHBoxLayout(self.pending_bar)
        pending_layout.setContentsMargins(14, 10, 14, 10)
        self.pending_text_lbl = QLabel(t("pending_booking_text"))
        self.pending_text_lbl.setObjectName("feedbackLabel")
        self.pending_retry_button = QPushButton(t("pending_booking_btn"))
        self.pending_retry_button.clicked.connect(self.on_retry_pending)
        pending_layout.addWidget(self.pending_text_lbl)
        pending_layout.addStretch(1)
        pending_layout.addWidget(self.pending_retry_button)
        self.pending_bar.setVisible(False)
        offers_layout.addWidget(self.pending_bar)

        self.state_banner = FeedbackBanner()
        offers_layout.addWidget(self.state_banner)

        self.empty_card = QFrame()
        self.empty_card.setObjectName("emptyStateCard")
        empty_layout = QVBoxLayout(self.empty_card)
        empty_layout.setContentsMargins(24, 34, 24, 34)
        empty_layout.setSpacing(10)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_title = QLabel(t("catalog_empty"))
        self.empty_title.setObjectName("mutedText")
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_action = QPushButton(t("hero_add_batch"))
        self.empty_action.setProperty("variant", "link")
        self.empty_action.clicked.connect(self.on_open_seller)
        empty_layout.addWidget(self.empty_title)
        empty_layout.addWidget(self.empty_action, alignment=Qt.AlignmentFlag.AlignCenter)
        self.empty_card.setVisible(False)
        offers_layout.addWidget(self.empty_card)

        self.grid = QGridLayout()
        self.grid.setSpacing(18)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        offers_layout.addLayout(self.grid)

        self.more_button = QPushButton(t("show_more"))
        self.more_button.setVisible(False)
        self.more_button.clicked.connect(lambda: self.load_catalog(append=True))
        offers_layout.addWidget(self.more_button, alignment=Qt.AlignmentFlag.AlignCenter)

        root.addWidget(self.offers_section)
        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        page_wrap.setAlignment(Qt.AlignmentFlag.AlignTop)
        page_wrap.addStretch(1)
        page_wrap.addWidget(inner, stretch=100)
        page_wrap.addStretch(1)
        self.scroll.setWidget(page)

        self.load_categories()

    def _populate_unit_combo(self) -> None:
        current = self.unit_combo.currentData() if self.unit_combo.count() else None
        self.unit_combo.blockSignals(True)
        self.unit_combo.clear()
        self.unit_combo.addItem(t("catalog_unit_all"), None)
        for value, label in unit_options():
            self.unit_combo.addItem(label, value)
        if current is not None:
            idx = self.unit_combo.findData(current)
            if idx >= 0:
                self.unit_combo.setCurrentIndex(idx)
        self.unit_combo.blockSignals(False)

    def _populate_sort_combo(self) -> None:
        current = self.sort_combo.currentData() if self.sort_combo.count() else "expires_asc"
        self.sort_combo.blockSignals(True)
        self.sort_combo.clear()
        for value, label in sort_options():
            self.sort_combo.addItem(label, value)
        idx = self.sort_combo.findData(current)
        if idx >= 0:
            self.sort_combo.setCurrentIndex(idx)
        self.sort_combo.blockSignals(False)

    def load_categories(self) -> None:
        try:
            cats = self.api.list_categories()
        except ApiError:
            cats = []
        self.categories = cats
        current = self.selected_category_slug
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem(t("catalog_category_all"), None)
        for cat in self.categories:
            icon = cat.get("icon", "")
            label = f"{icon} {cat['name']}".strip() if icon else cat["name"]
            self.category_combo.addItem(label, cat["slug"])
        if current is not None:
            idx = self.category_combo.findData(current)
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)
        self.category_combo.blockSignals(False)
        self._render_category_chips()

    def _clear_category_chips(self) -> None:
        while self.category_chips_grid.count():
            item = self.category_chips_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self.category_chips.clear()

    def _render_category_chips(self) -> None:
        self._clear_category_chips()
        total_active = sum(int(c.get("active_count", 0)) for c in self.categories)
        entries: list[tuple[str | None, str]] = [
            (
                None,
                f"{t('category_catalog_all')} ({total_active})" if total_active > 0 else t("category_catalog_all"),
            )
        ]
        for cat in self.categories:
            icon = cat.get("icon", "🍽️")
            cnt = int(cat.get("active_count", 0))
            lbl = f"{icon} {cat['name']} ({cnt})" if cnt > 0 else f"{icon} {cat['name']}"
            entries.append((cat["slug"], lbl))

        cols = 5
        for idx, (slug, text) in enumerate(entries):
            btn = QPushButton(text.replace("&", "&&"))
            btn.setObjectName("categoryChip")
            btn.setProperty("active", "true" if slug == self.selected_category_slug else "false")
            repolish(btn)
            btn.clicked.connect(lambda _=False, s=slug: self._select_category_slug(s))
            row, col = divmod(idx, cols)
            self.category_chips_grid.addWidget(btn, row, col)
            self.category_chips[slug] = btn
        for col in range(cols):
            self.category_chips_grid.setColumnStretch(col, 1)

    def _sync_category_chip_styles(self) -> None:
        for slug, btn in self.category_chips.items():
            btn.setProperty("active", "true" if slug == self.selected_category_slug else "false")
            repolish(btn)

    def _select_category_slug(self, slug: str | None) -> None:
        self.selected_category_slug = slug
        self._sync_category_chip_styles()
        self.category_combo.blockSignals(True)
        idx = self.category_combo.findData(slug) if slug else 0
        self.category_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.category_combo.blockSignals(False)
        self.load_catalog(append=False)

    def _on_category_combo_changed(self) -> None:
        self.selected_category_slug = self.category_combo.currentData()
        self._sync_category_chip_styles()
        self.load_catalog(append=False)

    def retranslate_ui(self) -> None:
        self.eyebrow_lbl.setText(t("hero_eyebrow"))
        self.hero_title.setText(t("hero_title_html"))
        self.hero_desc.setText(t("hero_desc"))
        self.browse_btn.setText(t("hero_browse"))
        self.hero_ai_btn.setText(t("hero_ai_btn"))
        self.add_batch_btn.setText(t("hero_add_batch"))
        self.ai_open_btn.setText(t("ai_open_assistant"))
        self.ai_refresh_btn.setText(t("refresh"))
        self.catalog_title_lbl.setText(t("catalog_title"))
        self.category_catalog_title.setText(t("category_catalog_title"))
        self.venue_filter_lbl.setText(t("venue_filter_label"))
        self.search_input.setPlaceholderText(t("catalog_search_ph"))
        self.clear_button.setToolTip(t("catalog_clear_tip"))
        self.search_button.setText(t("catalog_search_btn"))
        self.refresh_button.setText(t("refresh"))

        for key, chip in self.venue_chips.items():
            chip.setText(t("store_type_all") if key is None else store_type_label(key))

        self.city_input.setPlaceholderText(t("catalog_city_ph"))
        self._populate_unit_combo()
        self.max_price_input.setPlaceholderText(t("catalog_max_price_ph"))
        self._populate_sort_combo()
        self.favorites_filter_btn.setText(t("catalog_favorites_btn"))
        self.apply_filters_btn.setText(t("catalog_filter_btn"))
        self.reset_filters_btn.setText(t("clear"))
        self.compare_run_btn.setText(t("compare_run"))
        self.compare_clear_btn.setText(t("clear"))
        self.pending_text_lbl.setText(t("pending_booking_text"))
        self.pending_retry_button.setText(t("pending_booking_btn"))
        self.empty_action.setText(t("hero_add_batch"))
        self.more_button.setText(t("show_more"))
        self.footer.retranslate_ui()

        self._update_compare_bar()
        self.load_categories()
        self.load_catalog(append=False)
        self.load_ai_recommendations()

    def _select_store_type(self, store_type: str | None) -> None:
        self.selected_store_type = store_type
        for key, chip in self.venue_chips.items():
            chip.setProperty("active", "true" if key == store_type else "false")
            repolish(chip)
        self.load_catalog(append=False)

    def _scroll_to_offers(self) -> None:
        if not self.batches:
            self.load_catalog(append=False)
        content = self.scroll.widget()
        if content is not None:
            pos = self.offers_section.mapTo(content, QPoint(0, 0))
            self.scroll.verticalScrollBar().setValue(max(0, pos.y() - 16))

    def set_search_query(self, text: str) -> None:
        self.search_input.setText(text)

    def set_booking_feedback(self, message: str = "", tone: str = "") -> None:
        self.booking_feedback.set_message(message, tone)

    def set_pending_attempt(self, attempt: BookingAttempt | None) -> None:
        self.pending_bar.setVisible(attempt is not None)

    def set_favorites(self, fav_ids: set[str]) -> None:
        self.favorite_ids = set(fav_ids)
        is_buyer = self.api.user is not None and self.api.user.get("role") == "buyer"
        self.favorites_filter_btn.setVisible(is_buyer)
        if not is_buyer and self.favorites_only:
            self.favorites_only = False
            self.favorites_filter_btn.setProperty("checked", "false")
            repolish(self.favorites_filter_btn)
        if self.batches:
            self._render_cards()

    def _toggle_favorites_only(self) -> None:
        self.favorites_only = not self.favorites_only
        self.favorites_filter_btn.setProperty("checked", "true" if self.favorites_only else "false")
        repolish(self.favorites_filter_btn)
        self.load_catalog(append=False)

    def _handle_card_favorite(self, batch_id: str) -> None:
        saved = self.on_toggle_favorite(batch_id)
        if saved:
            self.favorite_ids.add(batch_id)
        else:
            self.favorite_ids.discard(batch_id)
        if self.favorites_only and not saved:
            self.load_catalog(append=False)
        else:
            self._render_cards()

    def _toggle_compare(self, batch_id: str) -> None:
        if batch_id in self.compare_ids:
            self.compare_ids.remove(batch_id)
        elif len(self.compare_ids) < 10:
            self.compare_ids.append(batch_id)
        self._update_compare_bar()
        self._render_cards()

    def clear_compare(self) -> None:
        self.compare_ids.clear()
        self._update_compare_bar()
        self._render_cards()

    def _update_compare_bar(self) -> None:
        count = len(self.compare_ids)
        self.compare_bar.setVisible(count > 0)
        if count == 1:
            self.compare_label.setText(t("compare_one"))
            self.compare_run_btn.setDisabled(True)
        else:
            self.compare_label.setText(t("compare_many", count=count))
            self.compare_run_btn.setDisabled(False)

    def _open_wsm_compare(self) -> None:
        if len(self.compare_ids) >= 2:
            self.on_open_compare(list(self.compare_ids))

    def _clear_search(self) -> None:
        self.search_input.clear()
        self.load_catalog(append=False)
        self.search_input.setFocus()

    def _reset_filters(self) -> None:
        self.search_input.clear()
        self.city_input.clear()
        self.max_price_input.clear()
        self.selected_store_type = None
        self.selected_category_slug = None
        for key, chip in self.venue_chips.items():
            chip.setProperty("active", "true" if key is None else "false")
            repolish(chip)
        self._sync_category_chip_styles()
        self.category_combo.blockSignals(True)
        self.category_combo.setCurrentIndex(0)
        self.category_combo.blockSignals(False)
        self.unit_combo.blockSignals(True)
        self.unit_combo.setCurrentIndex(0)
        self.unit_combo.blockSignals(False)
        self.sort_combo.blockSignals(True)
        self.sort_combo.setCurrentIndex(0)
        self.sort_combo.blockSignals(False)
        self.favorites_only = False
        self.favorites_filter_btn.setProperty("checked", "false")
        repolish(self.favorites_filter_btn)
        self.load_catalog(append=False)

    def _column_count(self) -> int:
        width = self.width()
        if width < 700:
            return 1
        if width < 1040:
            return 2
        return 3

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cols = self._column_count()
        if cols != self._last_columns and self.batches:
            self._render_cards()

    def _clear_ai_cards(self) -> None:
        while self.ai_cards_grid.count():
            item = self.ai_cards_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _render_ai_cards(self, entries: list[dict[str, Any]], *, is_highlight: bool) -> None:
        self._clear_ai_cards()
        role = self.api.user.get("role") if self.api.user else None
        cols = min(4, max(1, len(entries)))
        for idx, rec in enumerate(entries[:4]):
            batch = rec["batch"]
            product = batch["product"]
            store = batch["store"]
            pct = discount_percent(batch["regular_price"], batch["discount_price"])
            unit_text = unit_label(product["unit"])
            venue_text = store_type_label(store.get("store_type"))

            card = QFrame()
            card.setObjectName("aiCard")
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(0, 0, 0, 12)
            cl.setSpacing(6)

            cover = RemoteImageWidget(
                self.api,
                product.get("image_url"),
                height=112,
                radius=13.0,
                top_only=True,
                placeholder_text=venue_text,
            )
            cl.addWidget(cover)

            body = QWidget()
            bl = QVBoxLayout(body)
            bl.setContentsMargins(12, 4, 12, 0)
            bl.setSpacing(5)

            top = QHBoxLayout()
            top.setSpacing(5)
            badge_text = rec.get("tag") if is_highlight else f"AI · {rec['score']:.2f}"
            badge = QLabel(str(badge_text))
            badge.setObjectName("aiBadge")
            top.addWidget(badge)
            if pct > 0:
                disc_lbl = QLabel(f"−{pct}%")
                disc_lbl.setObjectName("discountBadge")
                top.addWidget(disc_lbl)
            top.addStretch(1)
            bl.addLayout(top)

            title = QLabel(product["name"])
            title.setStyleSheet("font-weight: 700; font-size: 14px;")
            title.setWordWrap(True)
            bl.addWidget(title)

            meta = QLabel(
                f"{store['name']} · {format_money(batch['discount_price'], batch.get('currency', 'KZT'))} · "
                f"{format_quantity(batch['quantity_available'])} {unit_text}"
            )
            meta.setObjectName("mutedText")
            meta.setWordWrap(True)
            bl.addWidget(meta)

            expl_text = rec.get("reason") if is_highlight else rec.get("explanation", "")
            expl = QLabel(expl_text)
            expl.setObjectName("mutedText")
            expl.setWordWrap(True)
            bl.addWidget(expl)

            bl.addStretch(1)
            btn_row = QHBoxLayout()
            btn_row.setSpacing(6)
            if role != "seller":
                book_btn = QPushButton(t("card_add_cart"))
                book_btn.setProperty("variant", "primary")
                book_btn.clicked.connect(lambda _=False, b=batch: self.on_book(b))
                btn_row.addWidget(book_btn, stretch=1)
            det_btn = QPushButton(t("card_details"))
            det_btn.setObjectName("cardSecondaryBtn")
            det_btn.clicked.connect(lambda _=False, b=batch: self.on_open_detail(b))
            btn_row.addWidget(det_btn)
            bl.addLayout(btn_row)
            cl.addWidget(body)

            self.ai_cards_grid.addWidget(card, 0, idx)
        for c in range(cols):
            self.ai_cards_grid.setColumnStretch(c, 1)

    def load_ai_recommendations(self) -> dict[str, Any] | None:
        self.ai_panel.setVisible(True)
        self._clear_ai_cards()
        is_buyer = self.api.user is not None and self.api.user.get("role") == "buyer" and bool(self.api.token)
        self.ai_feedback.set_message(t("ai_panel_loading"), "")

        if is_buyer:
            self.ai_title_label.setText(t("ai_panel_title_personal"))
            try:
                data = self.api.get_buyer_recommendations(limit=4)
            except ApiError as exc:
                self.ai_feedback.set_message(translate_api_error(exc), "error")
                return None

            self.last_ai_response = data
            cur = data.get("current_interactions", 0)
            req = data.get("required_interactions", 3)
            self.ai_meta_label.setText(
                t(
                    "ai_panel_meta_personal",
                    model=data.get("model_version", ""),
                    cur=cur,
                    req=req,
                    baseline=data.get("baseline_used", ""),
                )
            )
            if data.get("status") == "ok" and data.get("items"):
                self.ai_feedback.clear()
                self._render_ai_cards(data["items"], is_highlight=False)
                return data

            # Honest N/3 banner + fallback_items
            self.ai_feedback.set_message(t("ai_panel_insufficient", cur=cur, req=req), "")
            fallback = data.get("fallback_items") or []
            if fallback:
                self._render_ai_cards(fallback, is_highlight=False)
                return data
            # Fallback to public highlights if fallback_items empty
            try:
                hi = self.api.get_ai_highlights(lang=get_lang(), limit=4)
                if hi.get("items"):
                    self._render_ai_cards(hi["items"], is_highlight=True)
            except ApiError:
                pass
            return data

        # Guest / Seller / Admin -> public smart AI highlights
        self.ai_title_label.setText(t("ai_panel_title_highlights"))
        try:
            hi = self.api.get_ai_highlights(lang=get_lang(), limit=4)
        except ApiError as exc:
            self.ai_feedback.set_message(translate_api_error(exc), "error")
            return None

        self.last_ai_response = hi
        self.ai_meta_label.setText(t("ai_panel_meta_highlights", engine=hi.get("engine", "obalai-smart-rank-v2")))
        items = hi.get("items") or []
        if not items:
            self.ai_feedback.set_message(t("ai_panel_empty"), "")
            return hi
        self.ai_feedback.clear()
        self._render_ai_cards(items, is_highlight=True)
        return hi

    def _clear_grid(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _render_cards(self) -> None:
        self._clear_grid()
        cols = self._column_count()
        self._last_columns = cols
        for index, batch in enumerate(self.batches):
            bid = str(batch["batch_id"])
            card = ProductCard(
                self.api,
                batch,
                user=self.api.user,
                is_favorite=bid in self.favorite_ids,
                in_compare=bid in self.compare_ids,
                on_book=self.on_book,
                on_switch_to_buyer=self.on_switch_to_buyer,
                on_open_detail=self.on_open_detail,
                on_toggle_favorite=self._handle_card_favorite,
                on_toggle_compare=self._toggle_compare,
            )
            row, col = divmod(index, cols)
            self.grid.addWidget(card, row, col)
        for col in range(cols):
            self.grid.setColumnStretch(col, 1)

    def refresh_card_actions(self) -> None:
        is_buyer = self.api.user is not None and self.api.user.get("role") == "buyer"
        self.favorites_filter_btn.setVisible(is_buyer)
        if self.batches:
            self._render_cards()

    def find_batch(self, batch_id: str) -> dict[str, Any] | None:
        for batch in self.batches:
            if str(batch["batch_id"]) == str(batch_id):
                return batch
        return None

    def load_catalog(self, *, append: bool = False) -> list[dict[str, Any]]:
        if not append:
            self.offset = 0
            self.current_query = self.search_input.text().strip()
            self.batches = []
            self._clear_grid()
            self.count_label.setVisible(False)
            self.empty_card.setVisible(False)
        self.clear_button.setVisible(bool(self.current_query))
        self.more_button.setVisible(False)
        self.state_banner.set_message(t("catalog_loading"), "")

        max_price_raw = self.max_price_input.text().strip().replace(",", ".")
        if max_price_raw:
            try:
                if float(max_price_raw) < 0:
                    raise ValueError
            except ValueError:
                self.state_banner.set_message(t("catalog_invalid_price"), "error")
                return self.batches

        try:
            if self.favorites_only and self.api.user and self.api.user.get("role") == "buyer":
                fav_items = self.api.list_favorites()
                page = [item["batch"] for item in fav_items if item.get("is_available")]
                has_more = False
            else:
                page = self.api.list_catalog(
                    q=self.current_query,
                    city=self.city_input.text().strip(),
                    store_type=self.selected_store_type,
                    category=self.category_combo.currentData(),
                    unit=self.unit_combo.currentData(),
                    max_price=max_price_raw or None,
                    sort=self.sort_combo.currentData() or "expires_asc",
                    limit=PAGE_SIZE,
                    offset=self.offset,
                )
                has_more = len(page) == PAGE_SIZE
        except ApiError as exc:
            self.state_banner.set_message(translate_api_error(exc), "error")
            if append:
                self.more_button.setVisible(True)
            return self.batches

        self.batches.extend(page)
        self.offset += len(page)
        self._render_cards()
        self.state_banner.clear()

        if self.batches:
            self.count_label.setText(t("catalog_count", count=len(self.batches)))
            self.count_label.setVisible(True)
            self.empty_card.setVisible(False)
        else:
            self.count_label.setVisible(False)
            if self.favorites_only:
                empty_text = t("catalog_empty_fav")
            elif (
                self.current_query
                or self.city_input.text().strip()
                or self.selected_store_type
                or self.category_combo.currentData()
                or self.unit_combo.currentData()
                or max_price_raw
            ):
                empty_text = t("catalog_empty_filter")
            else:
                empty_text = t("catalog_empty")
            self.empty_title.setText(empty_text)
            self.empty_action.setVisible(not self.favorites_only and not self.current_query)
            self.empty_card.setVisible(True)

        self.more_button.setVisible(has_more)
        return self.batches
