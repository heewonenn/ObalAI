from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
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
from .formatting import (
    discount_percent,
    format_money,
    format_quantity,
    store_type_label,
    to_decimal,
    unit_label,
)
from .i18n import get_lang, store_type_options, t
from .widgets import FeedbackBanner, FormSymbol, RemoteImageWidget


DEFAULT_QUICK_PROMPTS: dict[str, list[str]] = {
    "kk": [
        "Мейрамханадан 2500 ₸ дейін кешкі ас жинап бер",
        "Бүгін мерзімі бітетін ең арзан тағамдар",
        "Жеңілдігі жоғары нан мен десерттер",
        "Екі адамға тиімді сет ұсын",
    ],
    "ru": [
        "Собери ужин из ресторана до 2500 ₸",
        "Что истекает сегодня с максимальной скидкой?",
        "Лучшая выпечка и десерты к кофе",
        "Выгодный набор на двоих до 4000 ₸",
    ],
    "en": [
        "Build a restaurant dinner under 2500 ₸",
        "Best deals expiring today",
        "Fresh bakery & desserts with high discount",
        "Value combo for two under 4000 ₸",
    ],
}


class AiAssistantDialog(QDialog):
    """Interactive ObalAi AI Assistant grounded in live PostgreSQL catalog data."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_add_batch: Callable[[dict[str, Any]], None],
        on_add_all_batches: Callable[[list[dict[str, Any]], bool], None],
        on_open_detail: Callable[[dict[str, Any]], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_add_batch = on_add_batch
        self.on_add_all_batches = on_add_all_batches
        self.on_open_detail = on_open_detail
        self.last_picks: list[dict[str, Any]] = []

        self.setWindowTitle(t("assistant_window_title"))
        self.setModal(True)
        self.resize(840, 700)
        self.setMinimumSize(640, 540)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        # Header
        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(FormSymbol("✨"))
        head_col = QVBoxLayout()
        head_col.setSpacing(2)
        title = QLabel(t("assistant_title"))
        title.setObjectName("dialogTitle")
        sub = QLabel(t("assistant_subtitle"))
        sub.setObjectName("mutedText")
        sub.setWordWrap(True)
        head_col.addWidget(title)
        head_col.addWidget(sub)
        head.addLayout(head_col, stretch=1)
        root.addLayout(head)

        # Quick prompt chips
        quick_lbl = QLabel(t("assistant_quick_label"))
        quick_lbl.setObjectName("mutedText")
        root.addWidget(quick_lbl)

        self.prompts_grid = QGridLayout()
        self.prompts_grid.setSpacing(8)
        root.addLayout(self.prompts_grid)
        self._render_quick_prompts(DEFAULT_QUICK_PROMPTS.get(get_lang(), DEFAULT_QUICK_PROMPTS["kk"]))

        # Query bar
        input_card = QFrame()
        input_card.setObjectName("filterBar")
        il = QHBoxLayout(input_card)
        il.setContentsMargins(12, 10, 12, 10)
        il.setSpacing(8)

        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText(t("assistant_input_ph"))
        self.query_input.setMaxLength(400)
        self.query_input.returnPressed.connect(self._submit)
        il.addWidget(self.query_input, stretch=4)

        self.budget_input = QLineEdit()
        self.budget_input.setPlaceholderText(t("assistant_budget_ph"))
        self.budget_input.setMaximumWidth(110)
        self.budget_input.returnPressed.connect(self._submit)
        il.addWidget(self.budget_input)

        self.store_type_combo = QComboBox()
        self.store_type_combo.addItem(t("store_type_all"), None)
        for key, label in store_type_options():
            self.store_type_combo.addItem(label, key)
        il.addWidget(self.store_type_combo)

        self.send_btn = QPushButton(t("assistant_send"))
        self.send_btn.setProperty("variant", "primary")
        self.send_btn.clicked.connect(self._submit)
        il.addWidget(self.send_btn)
        root.addWidget(input_card)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        # AI Answer + KPI summary
        self.answer_card = QFrame()
        self.answer_card.setObjectName("aiPanel")
        al = QVBoxLayout(self.answer_card)
        al.setContentsMargins(16, 14, 16, 14)
        al.setSpacing(10)

        self.answer_label = QLabel()
        self.answer_label.setWordWrap(True)
        al.addWidget(self.answer_label)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        self.kpi_total_val = QLabel("0 ₸")
        self.kpi_savings_val = QLabel("0 ₸")
        self.kpi_rescued_val = QLabel("0 kg")
        kpi_row.addWidget(self._make_kpi_chip(t("assistant_kpi_total"), self.kpi_total_val))
        kpi_row.addWidget(self._make_kpi_chip(t("assistant_kpi_savings"), self.kpi_savings_val))
        kpi_row.addWidget(self._make_kpi_chip(t("assistant_kpi_rescued"), self.kpi_rescued_val))
        al.addLayout(kpi_row)

        self.answer_card.setVisible(False)
        root.addWidget(self.answer_card)

        # Scrollable picks
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.picks_host = QWidget()
        self.picks_grid = QGridLayout(self.picks_host)
        self.picks_grid.setContentsMargins(0, 0, 4, 0)
        self.picks_grid.setSpacing(12)
        self.picks_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.picks_host)
        root.addWidget(scroll, stretch=1)

        # Footer action bar
        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.add_all_btn = QPushButton()
        self.add_all_btn.setVisible(False)
        self.add_all_btn.clicked.connect(lambda: self._handle_add_all(go_checkout=False))

        self.add_all_checkout_btn = QPushButton(t("assistant_add_all_checkout"))
        self.add_all_checkout_btn.setProperty("variant", "primary")
        self.add_all_checkout_btn.setVisible(False)
        self.add_all_checkout_btn.clicked.connect(lambda: self._handle_add_all(go_checkout=True))

        close_btn = QPushButton(t("close"))
        close_btn.clicked.connect(self.reject)

        footer.addWidget(self.add_all_btn)
        footer.addWidget(self.add_all_checkout_btn)
        footer.addStretch(1)
        footer.addWidget(close_btn)
        root.addLayout(footer)

        self.query_input.setFocus()

    def _make_kpi_chip(self, label_text: str, value_label: QLabel) -> QFrame:
        box = QFrame()
        box.setObjectName("kpiCard")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(12, 8, 12, 8)
        bl.setSpacing(2)
        lbl = QLabel(label_text)
        lbl.setObjectName("kpiLabel")
        value_label.setObjectName("kpiValue")
        bl.addWidget(lbl)
        bl.addWidget(value_label)
        return box

    def _clear_layout(self, layout: QGridLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _render_quick_prompts(self, prompts: list[str]) -> None:
        self._clear_layout(self.prompts_grid)
        for idx, text in enumerate(prompts[:4]):
            btn = QPushButton(f"✨ {text}")
            btn.setObjectName("promptChip")
            btn.clicked.connect(lambda _=False, q=text: self._run_quick_prompt(q))
            r, c = divmod(idx, 2)
            self.prompts_grid.addWidget(btn, r, c)

    def _run_quick_prompt(self, prompt_text: str) -> None:
        self.query_input.setText(prompt_text)
        self._submit()

    def _submit(self) -> None:
        query = self.query_input.text().strip()
        if not query:
            self.feedback.set_message(t("assistant_empty_query"), "error")
            self.query_input.setFocus()
            return

        budget_raw = self.budget_input.text().strip().replace(",", ".")
        if budget_raw:
            try:
                if float(budget_raw) < 0:
                    raise ValueError
            except ValueError:
                self.feedback.set_message(t("catalog_invalid_price"), "error")
                return

        self.send_btn.setDisabled(True)
        self.feedback.set_message(t("assistant_thinking"), "")
        try:
            data = self.api.ask_ai_assistant(
                query=query,
                lang=get_lang(),
                max_budget=budget_raw or None,
                store_type=self.store_type_combo.currentData(),
            )
        except ApiError as exc:
            self.send_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return

        self.send_btn.setDisabled(False)
        self.feedback.clear()

        if data.get("quick_prompts"):
            self._render_quick_prompts(data["quick_prompts"])

        self.answer_label.setText(data.get("answer", ""))
        self.kpi_total_val.setText(format_money(data.get("total_price_kzt", 0)))
        self.kpi_savings_val.setText(format_money(data.get("total_savings_kzt", 0)))
        self.kpi_rescued_val.setText(f"≈ {data.get('estimated_food_saved_kg', 0):.2f} {unit_label('kg')}")
        self.answer_card.setVisible(True)

        picks = data.get("picks", [])
        self.last_picks = [p["batch"] for p in picks if p.get("batch")]
        self._render_picks(picks)

        role = self.api.user.get("role") if self.api.user else None
        can_add = len(self.last_picks) > 0 and role != "seller"
        self.add_all_btn.setText(t("assistant_add_all", count=len(self.last_picks)))
        self.add_all_btn.setVisible(can_add)
        self.add_all_checkout_btn.setVisible(can_add)

    def _render_picks(self, picks: list[dict[str, Any]]) -> None:
        self._clear_layout(self.picks_grid)
        role = self.api.user.get("role") if self.api.user else None

        for idx, pick in enumerate(picks):
            batch = pick["batch"]
            product = batch["product"]
            store = batch["store"]
            pct = discount_percent(batch["regular_price"], batch["discount_price"])
            currency = batch.get("currency", "KZT")

            card = QFrame()
            card.setObjectName("aiCard")
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(0, 0, 0, 12)
            cl.setSpacing(8)

            cover = RemoteImageWidget(
                self.api,
                product.get("image_url"),
                height=128,
                radius=13.0,
                top_only=True,
                placeholder_text=store_type_label(store.get("store_type")),
            )
            cl.addWidget(cover)

            body = QWidget()
            bl = QVBoxLayout(body)
            bl.setContentsMargins(14, 2, 14, 2)
            bl.setSpacing(6)

            badges = QHBoxLayout()
            badges.setSpacing(6)
            match_pct = int(round(float(pick.get("match_score", 0)) * 100))
            m_badge = QLabel(t("assistant_match", pct=match_pct))
            m_badge.setObjectName("aiBadge")
            badges.addWidget(m_badge)

            v_badge = QLabel(store_type_label(store.get("store_type")))
            v_badge.setObjectName("venueBadge")
            badges.addWidget(v_badge)

            if pct > 0:
                d_badge = QLabel(f"−{pct}%")
                d_badge.setObjectName("discountBadge")
                badges.addWidget(d_badge)
            badges.addStretch(1)
            bl.addLayout(badges)

            name_lbl = QLabel(product["name"])
            name_lbl.setObjectName("productTitle")
            name_lbl.setWordWrap(True)
            bl.addWidget(name_lbl)

            store_lbl = QLabel(f"{store['name']} · {store['city']}")
            store_lbl.setObjectName("mutedText")
            store_lbl.setWordWrap(True)
            bl.addWidget(store_lbl)

            price_row = QHBoxLayout()
            p_lbl = QLabel(format_money(batch["discount_price"], currency))
            p_lbl.setObjectName("priceLabel")
            price_row.addWidget(p_lbl)
            if to_decimal(batch["regular_price"]) > to_decimal(batch["discount_price"]):
                old_lbl = QLabel(format_money(batch["regular_price"], currency))
                old_lbl.setObjectName("oldPriceLabel")
                price_row.addWidget(old_lbl)
            price_row.addStretch(1)
            bl.addLayout(price_row)

            why_lbl = QLabel(pick.get("why", ""))
            why_lbl.setObjectName("mutedText")
            why_lbl.setWordWrap(True)
            bl.addWidget(why_lbl)

            stock_lbl = QLabel(
                t("card_stock", qty=format_quantity(batch["quantity_available"]), unit=unit_label(product["unit"]))
            )
            stock_lbl.setObjectName("mutedText")
            bl.addWidget(stock_lbl)

            actions = QHBoxLayout()
            actions.setSpacing(8)
            if role != "seller":
                add_btn = QPushButton(t("card_add_cart"))
                add_btn.setProperty("variant", "primary")
                add_btn.clicked.connect(lambda _=False, b=batch: self._handle_add_single(b))
                actions.addWidget(add_btn, stretch=1)
            if self.on_open_detail is not None:
                det_btn = QPushButton(t("card_details"))
                det_btn.setObjectName("cardSecondaryBtn")
                det_btn.clicked.connect(lambda _=False, b=batch: (self.accept(), self.on_open_detail(b)))
                actions.addWidget(det_btn)
            bl.addLayout(actions)
            cl.addWidget(body)

            r, c = divmod(idx, 2)
            self.picks_grid.addWidget(card, r, c)

        self.picks_grid.setColumnStretch(0, 1)
        self.picks_grid.setColumnStretch(1, 1)

    def _handle_add_single(self, batch: dict[str, Any]) -> None:
        self.on_add_batch(batch)
        self.feedback.set_message(t("cart_item_added", name=batch["product"]["name"]), "success")

    def _handle_add_all(self, *, go_checkout: bool) -> None:
        if not self.last_picks:
            return
        self.on_add_all_batches(list(self.last_picks), go_checkout)
        if go_checkout:
            self.accept()
        else:
            self.feedback.set_message(t("assistant_added_all", count=len(self.last_picks)), "success")
