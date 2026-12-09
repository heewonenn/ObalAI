from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import uuid
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .formatting import format_decimal_api, format_quantity, to_decimal, unit_label
from .i18n import store_type_options, t
from .widgets import FeedbackBanner, FormSymbol, load_logo_pixmap


@dataclass
class BookingDraft:
    batch_id: str
    name: str
    unit: str
    available: Decimal
    quantity: Decimal | None = None


@dataclass
class BookingAttempt:
    batch_id: str
    name: str
    unit: str
    quantity: str
    idempotency_key: str


class AuthDialog(QDialog):
    """Login and registration dialog communicating with FastAPI /api/auth/*."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        mode: str = "login",
        default_role: str = "buyer",
        context_message: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.mode = "register" if mode == "register" else "login"
        self.default_role = default_role if default_role in {"buyer", "seller"} else "buyer"
        self.setModal(True)
        self.setMinimumWidth(460)
        self.setMaximumHeight(760)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(10)

        logo_label = QLabel()
        logo_label.setPixmap(load_logo_pixmap(38))
        logo_label.setFixedSize(38, 38)
        root.addWidget(logo_label)

        self.title_label = QLabel()
        self.title_label.setObjectName("dialogTitle")
        root.addWidget(self.title_label)

        self.context_banner = FeedbackBanner()
        root.addWidget(self.context_banner)
        if context_message:
            self.context_banner.set_message(context_message, "")

        # Registration-only profile fields (Full Name & Phone)
        self.profile_fields_box = QWidget()
        pf_layout = QVBoxLayout(self.profile_fields_box)
        pf_layout.setContentsMargins(0, 0, 0, 0)
        pf_layout.setSpacing(8)

        pf_layout.addWidget(QLabel(t("auth_full_name")))
        self.full_name_input = QLineEdit()
        self.full_name_input.setMaxLength(160)
        self.full_name_input.setPlaceholderText(t("auth_full_name_ph"))
        pf_layout.addWidget(self.full_name_input)

        pf_layout.addWidget(QLabel(t("auth_phone")))
        self.phone_input = QLineEdit()
        self.phone_input.setMaxLength(32)
        self.phone_input.setPlaceholderText(t("auth_phone_ph"))
        pf_layout.addWidget(self.phone_input)
        root.addWidget(self.profile_fields_box)

        # Email
        root.addWidget(QLabel(t("auth_email")))
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("email@example.com")
        root.addWidget(self.email_input)

        # Password
        root.addWidget(QLabel(t("auth_password")))
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMaxLength(128)
        root.addWidget(self.password_input)

        # Confirm Password (register only)
        self.confirm_pw_box = QWidget()
        cp_layout = QVBoxLayout(self.confirm_pw_box)
        cp_layout.setContentsMargins(0, 0, 0, 0)
        cp_layout.setSpacing(6)
        cp_layout.addWidget(QLabel(t("auth_password_confirm")))
        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input.setMaxLength(128)
        self.confirm_password_input.setPlaceholderText(t("auth_password_confirm_ph"))
        cp_layout.addWidget(self.confirm_password_input)
        root.addWidget(self.confirm_pw_box)

        # Role selection (register only)
        self.role_box = QFrame()
        role_layout = QVBoxLayout(self.role_box)
        role_layout.setContentsMargins(0, 4, 0, 4)
        role_layout.setSpacing(6)
        role_layout.addWidget(QLabel(t("auth_role_label")))
        radio_row = QHBoxLayout()
        self.buyer_radio = QRadioButton(t("role_buyer"))
        self.seller_radio = QRadioButton(t("role_seller"))
        self.role_group = QButtonGroup(self)
        self.role_group.addButton(self.buyer_radio)
        self.role_group.addButton(self.seller_radio)
        if self.default_role == "seller":
            self.seller_radio.setChecked(True)
        else:
            self.buyer_radio.setChecked(True)
        self.buyer_radio.toggled.connect(self._sync_seller_fields)
        self.seller_radio.toggled.connect(self._sync_seller_fields)
        radio_row.addWidget(self.buyer_radio)
        radio_row.addWidget(self.seller_radio)
        radio_row.addStretch(1)
        role_layout.addLayout(radio_row)
        root.addWidget(self.role_box)

        # Seller quick venue creation fields (register + seller only)
        self.seller_store_box = QFrame()
        self.seller_store_box.setObjectName("storeSummary")
        ss_layout = QVBoxLayout(self.seller_store_box)
        ss_layout.setContentsMargins(14, 12, 14, 12)
        ss_layout.setSpacing(7)

        ss_title = QLabel(t("auth_seller_store_section"))
        ss_title.setObjectName("stepLabel")
        ss_layout.addWidget(ss_title)

        ss_layout.addWidget(QLabel(t("auth_store_type")))
        self.store_type_combo = QComboBox()
        for key, label in store_type_options():
            self.store_type_combo.addItem(label, key)
        ss_layout.addWidget(self.store_type_combo)

        ss_layout.addWidget(QLabel(t("auth_store_name")))
        self.store_name_input = QLineEdit()
        self.store_name_input.setMaxLength(160)
        self.store_name_input.setPlaceholderText(t("auth_store_name_ph"))
        ss_layout.addWidget(self.store_name_input)

        city_addr = QHBoxLayout()
        city_col = QVBoxLayout()
        city_col.setSpacing(4)
        city_col.addWidget(QLabel(t("auth_store_city")))
        self.store_city_input = QLineEdit()
        self.store_city_input.setMaxLength(120)
        self.store_city_input.setPlaceholderText(t("auth_store_city_ph"))
        city_col.addWidget(self.store_city_input)

        addr_col = QVBoxLayout()
        addr_col.setSpacing(4)
        addr_col.addWidget(QLabel(t("auth_store_address")))
        self.store_address_input = QLineEdit()
        self.store_address_input.setMaxLength(500)
        self.store_address_input.setPlaceholderText(t("auth_store_address_ph"))
        addr_col.addWidget(self.store_address_input)

        city_addr.addLayout(city_col, stretch=1)
        city_addr.addLayout(addr_col, stretch=2)
        ss_layout.addLayout(city_addr)
        root.addWidget(self.seller_store_box)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        self.submit_button = QPushButton()
        self.submit_button.setProperty("variant", "primary")
        self.submit_button.clicked.connect(self._submit)
        root.addWidget(self.submit_button)

        self.forgot_button = QPushButton("Құпиясөзді ұмыттыңыз ба? / Қалпына келтіру")
        self.forgot_button.setProperty("variant", "link")
        self.forgot_button.clicked.connect(self._open_password_reset)
        root.addWidget(self.forgot_button, alignment=Qt.AlignmentFlag.AlignLeft)

        footer = QHBoxLayout()
        self.toggle_button = QPushButton()
        self.toggle_button.setProperty("variant", "link")
        self.toggle_button.clicked.connect(self._toggle_mode)
        self.cancel_button = QPushButton(t("close"))
        self.cancel_button.clicked.connect(self.reject)
        footer.addWidget(self.toggle_button)
        footer.addStretch(1)
        footer.addWidget(self.cancel_button)
        root.addLayout(footer)

        scroll.setWidget(content)
        outer.addWidget(scroll)

        self.password_input.returnPressed.connect(self._submit)
        self.confirm_password_input.returnPressed.connect(self._submit)
        self.email_input.returnPressed.connect(self._submit)

        self._apply_mode()
        self.email_input.setFocus()

    def _sync_seller_fields(self) -> None:
        show = self.mode == "register" and self.seller_radio.isChecked()
        self.seller_store_box.setVisible(show)
        self.adjustSize()

    def _apply_mode(self) -> None:
        registering = self.mode == "register"
        self.setWindowTitle(t("auth_win_register") if registering else t("auth_win_login"))
        self.title_label.setText(t("auth_register_title") if registering else t("auth_login_title"))
        self.profile_fields_box.setVisible(registering)
        self.confirm_pw_box.setVisible(registering)
        self.role_box.setVisible(registering)
        self.seller_store_box.setVisible(registering and self.seller_radio.isChecked())
        self.forgot_button.setVisible(not registering)
        self.submit_button.setText(t("auth_submit_register") if registering else t("auth_submit_login"))
        self.toggle_button.setText(t("auth_toggle_to_login") if registering else t("auth_toggle_to_register"))
        self.password_input.setPlaceholderText(t("auth_password_ph_reg") if registering else t("auth_password"))
        self.resize(480, 680 if (registering and self.seller_radio.isChecked()) else (560 if registering else 380))

    def _toggle_mode(self) -> None:
        self.mode = "login" if self.mode == "register" else "register"
        self.feedback.clear()
        self._apply_mode()

    def _open_password_reset(self) -> None:
        dlg = PasswordResetDialog(self.api, initial_email=self.email_input.text().strip(), parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.email_input.setText(dlg.email_input.text().strip())
            self.password_input.clear()
            self.feedback.set_message("Құпиясөз сәтті жаңартылды! Жаңа құпиясөзбен кіріңіз.", "success")

    def _set_busy(self, busy: bool) -> None:
        for w in (
            self.submit_button,
            self.toggle_button,
            self.cancel_button,
            self.email_input,
            self.password_input,
            self.confirm_password_input,
            self.full_name_input,
            self.phone_input,
            self.buyer_radio,
            self.seller_radio,
            self.store_type_combo,
            self.store_name_input,
            self.store_city_input,
            self.store_address_input,
        ):
            w.setDisabled(busy)

    def _submit(self) -> None:
        email = self.email_input.text().strip()
        password = self.password_input.text()
        if not email or "@" not in email:
            self.feedback.set_message(t("auth_err_email"), "error")
            self.email_input.setFocus()
            return
        if self.mode == "register" and len(password) < 8:
            self.feedback.set_message(t("auth_err_pw_short"), "error")
            self.password_input.setFocus()
            return
        if not password:
            self.feedback.set_message(t("auth_err_pw_empty"), "error")
            self.password_input.setFocus()
            return

        role = "seller" if self.seller_radio.isChecked() else "buyer"
        store_name = self.store_name_input.text().strip()
        store_city = self.store_city_input.text().strip()
        store_address = self.store_address_input.text().strip()

        if self.mode == "register":
            if password != self.confirm_password_input.text():
                self.feedback.set_message(t("auth_err_pw_mismatch"), "error")
                self.confirm_password_input.setFocus()
                return
            if role == "seller":
                filled = [bool(store_name), bool(store_city), bool(store_address)]
                if any(filled) and not all(filled):
                    self.feedback.set_message(t("auth_err_store_partial"), "error")
                    return

        self.feedback.clear()
        self._set_busy(True)
        registered = False
        try:
            if self.mode == "register":
                self.api.register(
                    email=email,
                    password=password,
                    role=role,
                    full_name=self.full_name_input.text().strip() or None,
                    phone=self.phone_input.text().strip() or None,
                    store_name=store_name or None,
                    store_type=self.store_type_combo.currentData() if role == "seller" else None,
                    store_city=store_city or None,
                    store_address=store_address or None,
                )
                registered = True
            self.api.login(email=email, password=password)
        except ApiError as exc:
            if registered:
                self.mode = "login"
                self._apply_mode()
            self.feedback.set_message(translate_api_error(exc), "error")
            self._set_busy(False)
            return
        except Exception as exc:
            self.feedback.set_message(translate_api_error(exc), "error")
            self._set_busy(False)
            return

        self._set_busy(False)
        self.accept()


class BookingDialog(QDialog):
    """Reservation dialog supporting buyers, guest auth handoff, and idempotent retries."""

    RESULT_AUTH_REQUESTED = 100

    def __init__(
        self,
        api: ObalApiClient,
        *,
        draft: BookingDraft,
        pending_attempt: BookingAttempt | None = None,
        on_attempt_changed=None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.draft = draft
        self.pending_attempt = pending_attempt
        self.on_attempt_changed = on_attempt_changed
        self.completed_order: dict[str, Any] | None = None
        self.rejected_error_message: str | None = None
        self.requested_auth_mode: str | None = None
        self.selected_quantity: Decimal = Decimal("1")

        self.setWindowTitle(t("app_title"))
        self.setModal(True)
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(12)

        root.addWidget(FormSymbol("✓"))

        title = QLabel(t("checkout_confirm_btn").replace("  →", ""))
        title.setObjectName("dialogTitle")
        root.addWidget(title)

        product_label = QLabel(draft.name)
        product_label.setObjectName("productTitle")
        product_label.setWordWrap(True)
        root.addWidget(product_label)

        unit_text = unit_label(draft.unit)
        self.available_label = QLabel(t("card_stock", qty=format_quantity(draft.available), unit=unit_text))
        self.available_label.setObjectName("mutedText")
        self.available_label.setWordWrap(True)
        root.addWidget(self.available_label)

        root.addWidget(QLabel(t("detail_qty_label", unit=unit_text)))

        self.quantity_input = QDoubleSpinBox()
        self.quantity_input.setDecimals(3)
        self.quantity_input.setMinimum(0.001)
        self.quantity_input.setMaximum(999_999_999.999)
        self.quantity_input.setSingleStep(1.0 if draft.unit != "kg" else 0.5)

        if pending_attempt is not None:
            initial_qty = to_decimal(pending_attempt.quantity)
            self.quantity_input.setValue(float(initial_qty))
            self.quantity_input.setReadOnly(True)
            self.quantity_input.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        else:
            default_qty = draft.quantity
            if default_qty is None:
                default_qty = draft.available if draft.available < Decimal("1") else Decimal("1")
            if default_qty > draft.available and draft.available > 0:
                default_qty = draft.available
            self.quantity_input.setMaximum(max(float(draft.available), 0.001))
            self.quantity_input.setValue(float(default_qty))
        root.addWidget(self.quantity_input)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        is_buyer = self.api.user is not None and self.api.user.get("role") == "buyer"
        is_guest = self.api.user is None

        if is_buyer:
            self.submit_button = QPushButton(
                t("pending_booking_btn") if pending_attempt is not None else t("checkout_confirm_btn")
            )
            self.submit_button.setProperty("variant", "primary")
            self.submit_button.clicked.connect(self._submit_booking)
            root.addWidget(self.submit_button)
        elif is_guest:
            self.feedback.set_message(t("ctx_checkout_auth"), "")
            auth_buttons = QHBoxLayout()
            auth_buttons.setSpacing(10)
            self.login_button = QPushButton(t("auth_submit_login"))
            self.login_button.setProperty("variant", "primary")
            self.login_button.clicked.connect(lambda: self._request_auth("login"))
            self.register_button = QPushButton(t("checkout_guest_register"))
            self.register_button.clicked.connect(lambda: self._request_auth("register"))
            auth_buttons.addWidget(self.login_button)
            auth_buttons.addWidget(self.register_button)
            root.addLayout(auth_buttons)
        else:
            self.feedback.set_message(t("card_seller_hint"), "error")
            self.switch_button = QPushButton(t("card_switch_buyer"))
            self.switch_button.setProperty("variant", "primary")
            self.switch_button.clicked.connect(lambda: self._request_auth("login"))
            root.addWidget(self.switch_button)

        self.close_button = QPushButton(t("close"))
        self.close_button.clicked.connect(self.reject)
        root.addWidget(self.close_button, alignment=Qt.AlignmentFlag.AlignRight)

    def _current_quantity_decimal(self) -> Decimal:
        return to_decimal(f"{self.quantity_input.value():.3f}")

    def _request_auth(self, mode: str) -> None:
        self.requested_auth_mode = mode
        self.selected_quantity = self._current_quantity_decimal()
        self.done(self.RESULT_AUTH_REQUESTED)

    def _set_busy(self, busy: bool) -> None:
        if hasattr(self, "submit_button"):
            self.submit_button.setDisabled(busy)
        self.close_button.setDisabled(busy)
        if self.pending_attempt is None:
            self.quantity_input.setReadOnly(busy)

    def _submit_booking(self) -> None:
        if not self.api.token or not self.api.user or self.api.user.get("role") != "buyer":
            self.feedback.set_message(t("card_seller_hint"), "error")
            return

        if self.pending_attempt is None:
            qty_dec = self._current_quantity_decimal()
            if qty_dec <= 0:
                return
            attempt = BookingAttempt(
                batch_id=self.draft.batch_id,
                name=self.draft.name,
                unit=self.draft.unit,
                quantity=format_decimal_api(qty_dec, places=3),
                idempotency_key=str(uuid.uuid4()),
            )
            self.pending_attempt = attempt
            if self.on_attempt_changed is not None:
                self.on_attempt_changed(attempt)
        else:
            attempt = self.pending_attempt

        self._set_busy(True)
        self.quantity_input.setReadOnly(True)
        self.feedback.set_message(t("checkout_submitting"), "")

        try:
            order = self.api.create_reservation(
                batch_id=attempt.batch_id,
                quantity=attempt.quantity,
                idempotency_key=attempt.idempotency_key,
            )
        except ApiError as exc:
            self._set_busy(False)
            if exc.status_code in {400, 403, 404, 409, 422}:
                self.pending_attempt = None
                if self.on_attempt_changed is not None:
                    self.on_attempt_changed(None)
                self.rejected_error_message = translate_api_error(exc)
                self.reject()
                return
            if exc.status_code == 401:
                self.rejected_error_message = translate_api_error(exc)
                self.reject()
                return
            self.submit_button.setText(t("pending_booking_btn"))
            self.feedback.set_message(t("pending_booking_text"), "error")
            return

        self.pending_attempt = None
        if self.on_attempt_changed is not None:
            self.on_attempt_changed(None)
        self.completed_order = order
        self._set_busy(False)
        self.accept()


class PasswordResetDialog(QDialog):
    """Two-step password recovery dialog backed by POST /api/auth/forgot-password & /reset-password."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        initial_email: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.setWindowTitle("ObalAi — Құпиясөзді қалпына келтіру")
        self.setModal(True)
        self.setMinimumWidth(460)

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(10)

        logo_label = QLabel()
        logo_label.setPixmap(load_logo_pixmap(34))
        logo_label.setFixedSize(34, 34)
        root.addWidget(logo_label)

        title = QLabel("Құпиясөзді қалпына келтіру")
        title.setObjectName("dialogTitle")
        root.addWidget(title)

        sub = QLabel(
            "1-қадам: тіркелген email енгізіп 6 таңбалы код алыңыз. "
            "2-қадам: код пен жаңа құпиясөзді растаңыз."
        )
        sub.setObjectName("mutedText")
        sub.setWordWrap(True)
        root.addWidget(sub)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        root.addWidget(QLabel("Электрондық пошта"))
        email_row = QHBoxLayout()
        self.email_input = QLineEdit(initial_email)
        self.email_input.setPlaceholderText("email@example.com")
        self.send_code_btn = QPushButton("✉️ Код жіберу")
        self.send_code_btn.setProperty("variant", "primary")
        self.send_code_btn.clicked.connect(self._send_code)
        email_row.addWidget(self.email_input, stretch=1)
        email_row.addWidget(self.send_code_btn)
        root.addLayout(email_row)

        root.addWidget(QLabel("6 таңбалы растау коды"))
        self.code_input = QLineEdit()
        self.code_input.setMaxLength(6)
        self.code_input.setPlaceholderText("Мысалы: 482910")
        root.addWidget(self.code_input)

        root.addWidget(QLabel("Жаңа құпиясөз (кемінде 8 таңба)"))
        self.new_pw_input = QLineEdit()
        self.new_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_pw_input.setMaxLength(128)
        root.addWidget(self.new_pw_input)

        root.addWidget(QLabel("Жаңа құпиясөзді растау"))
        self.confirm_pw_input = QLineEdit()
        self.confirm_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_pw_input.setMaxLength(128)
        root.addWidget(self.confirm_pw_input)

        btn_row = QHBoxLayout()
        self.reset_btn = QPushButton("Құпиясөзді жаңарту")
        self.reset_btn.setProperty("variant", "primary")
        self.reset_btn.clicked.connect(self._reset_password)
        self.close_btn = QPushButton(t("close"))
        self.close_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.reset_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

    def _send_code(self) -> None:
        email = self.email_input.text().strip()
        if "@" not in email:
            self.feedback.set_message("Дұрыс электрондық пошта мекенжайын енгізіңіз.", "error")
            return
        self.send_code_btn.setDisabled(True)
        try:
            res = self.api.forgot_password(email)
        except ApiError as exc:
            self.send_code_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.send_code_btn.setDisabled(False)
        msg = res.get("message", "Код жіберілді.")
        if res.get("dev_code"):
            msg += f" (Outbox коды: {res['dev_code']})"
            self.code_input.setText(str(res["dev_code"]))
        self.feedback.set_message(msg, "success")

    def _reset_password(self) -> None:
        email = self.email_input.text().strip()
        code = self.code_input.text().strip()
        pw = self.new_pw_input.text()
        conf = self.confirm_pw_input.text()
        if "@" not in email or len(code) != 6 or not code.isdigit():
            self.feedback.set_message("Email және 6 таңбалы сандық кодты енгізіңіз.", "error")
            return
        if len(pw) < 8:
            self.feedback.set_message("Жаңа құпиясөз кемінде 8 таңбадан тұруы тиіс.", "error")
            return
        if pw != conf:
            self.feedback.set_message("Құпиясөздер сәйкес келмейді.", "error")
            return
        self.reset_btn.setDisabled(True)
        try:
            self.api.reset_password(email, code, pw)
        except ApiError as exc:
            self.reset_btn.setDisabled(False)
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.reset_btn.setDisabled(False)
        self.accept()
