from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .formatting import format_datetime, role_label
from .i18n import t
from .widgets import FeedbackBanner, FormSymbol, SiteFooter


class ProfileView(QWidget):
    """Signed-in user profile management (Full Name, Phone, Default Delivery Address + Password change)."""

    def __init__(
        self,
        api: ObalApiClient,
        *,
        on_request_auth: Callable[[str, str], None],
        on_profile_updated: Callable[[], None],
        on_back_to_catalog: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.on_request_auth = on_request_auth
        self.on_profile_updated = on_profile_updated
        self.on_back_to_catalog = on_back_to_catalog

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        page_wrap = QHBoxLayout(page)
        page_wrap.setContentsMargins(32, 24, 32, 24)
        page_wrap.setAlignment(Qt.AlignmentFlag.AlignTop)

        content = QWidget()
        content.setMaximumWidth(1040)
        root = QVBoxLayout(content)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)

        self.back_btn: QPushButton | None = None
        if self.on_back_to_catalog is not None:
            self.back_btn = QPushButton(t("back_to_catalog"))
            self.back_btn.setProperty("variant", "link")
            self.back_btn.clicked.connect(self.on_back_to_catalog)
            root.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.heading = QLabel(t("profile_title"))
        self.heading.setObjectName("pageTitle")
        self.subtitle = QLabel(t("profile_subtitle"))
        self.subtitle.setObjectName("mutedText")
        self.subtitle.setWordWrap(True)
        root.addWidget(self.heading)
        root.addWidget(self.subtitle)

        # Gate card for guests
        self.gate_card = QFrame()
        self.gate_card.setObjectName("surfaceCard")
        self.gate_card.setMaximumWidth(640)
        gl = QVBoxLayout(self.gate_card)
        gl.setContentsMargins(26, 24, 26, 24)
        gl.setSpacing(12)
        gl.addWidget(FormSymbol("👤"))
        self.gate_title = QLabel(t("profile_gate_title"))
        self.gate_title.setObjectName("sectionTitle")
        self.gate_msg = QLabel(t("profile_gate_msg"))
        self.gate_msg.setObjectName("mutedText")
        self.gate_msg.setWordWrap(True)
        self.gate_login_btn = QPushButton(t("auth_submit_login"))
        self.gate_login_btn.setProperty("variant", "primary")
        self.gate_login_btn.clicked.connect(lambda: self.on_request_auth("login", "buyer"))
        gl.addWidget(self.gate_title)
        gl.addWidget(self.gate_msg)
        gl.addWidget(self.gate_login_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        root.addWidget(self.gate_card)

        # Workspace
        self.workspace = QWidget()
        cols = QHBoxLayout(self.workspace)
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(20)

        # Card 1: Personal Info
        info_card = QFrame()
        info_card.setObjectName("surfaceCard")
        il = QVBoxLayout(info_card)
        il.setContentsMargins(22, 20, 22, 20)
        il.setSpacing(10)

        self.info_step = QLabel(t("profile_step_info"))
        self.info_step.setObjectName("stepLabel")
        self.info_title = QLabel(t("profile_info_title"))
        self.info_title.setObjectName("sectionTitle")
        il.addWidget(self.info_step)
        il.addWidget(self.info_title)

        self.account_meta = QLabel()
        self.account_meta.setObjectName("mutedText")
        self.account_meta.setWordWrap(True)
        il.addWidget(self.account_meta)

        self.info_feedback = FeedbackBanner()
        il.addWidget(self.info_feedback)

        self.lbl_name = QLabel(t("auth_full_name"))
        self.full_name_input = QLineEdit()
        self.full_name_input.setMaxLength(160)
        self.full_name_input.setPlaceholderText(t("auth_full_name_ph"))
        il.addWidget(self.lbl_name)
        il.addWidget(self.full_name_input)

        self.lbl_phone = QLabel(t("auth_phone"))
        self.phone_input = QLineEdit()
        self.phone_input.setMaxLength(32)
        self.phone_input.setPlaceholderText(t("auth_phone_ph"))
        il.addWidget(self.lbl_phone)
        il.addWidget(self.phone_input)

        self.lbl_addr = QLabel(t("profile_default_addr"))
        self.address_input = QLineEdit()
        self.address_input.setMaxLength(500)
        self.address_input.setPlaceholderText(t("profile_default_addr_ph"))
        il.addWidget(self.lbl_addr)
        il.addWidget(self.address_input)

        self.save_profile_btn = QPushButton(t("profile_save_btn"))
        self.save_profile_btn.setProperty("variant", "primary")
        self.save_profile_btn.clicked.connect(self._save_profile)
        il.addSpacing(4)
        il.addWidget(self.save_profile_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        il.addStretch(1)

        # Card 2: Change Password
        pw_card = QFrame()
        pw_card.setObjectName("surfaceCard")
        pl = QVBoxLayout(pw_card)
        pl.setContentsMargins(22, 20, 22, 20)
        pl.setSpacing(10)

        self.pw_step = QLabel(t("profile_step_pw"))
        self.pw_step.setObjectName("stepLabel")
        self.pw_title = QLabel(t("profile_pw_title"))
        self.pw_title.setObjectName("sectionTitle")
        pl.addWidget(self.pw_step)
        pl.addWidget(self.pw_title)

        self.pw_feedback = FeedbackBanner()
        pl.addWidget(self.pw_feedback)

        self.lbl_cur_pw = QLabel(t("profile_cur_pw"))
        self.cur_pw_input = QLineEdit()
        self.cur_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.cur_pw_input.setMaxLength(128)
        pl.addWidget(self.lbl_cur_pw)
        pl.addWidget(self.cur_pw_input)

        self.lbl_new_pw = QLabel(t("profile_new_pw"))
        self.new_pw_input = QLineEdit()
        self.new_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_pw_input.setMaxLength(128)
        pl.addWidget(self.lbl_new_pw)
        pl.addWidget(self.new_pw_input)

        self.lbl_confirm_pw = QLabel(t("profile_confirm_pw"))
        self.confirm_pw_input = QLineEdit()
        self.confirm_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_pw_input.setMaxLength(128)
        pl.addWidget(self.lbl_confirm_pw)
        pl.addWidget(self.confirm_pw_input)

        self.change_pw_btn = QPushButton(t("profile_change_pw_btn"))
        self.change_pw_btn.setProperty("variant", "dark")
        self.change_pw_btn.clicked.connect(self._change_password)
        pl.addSpacing(4)
        pl.addWidget(self.change_pw_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        pl.addStretch(1)

        cols.addWidget(info_card, stretch=11)
        cols.addWidget(pw_card, stretch=9)
        root.addWidget(self.workspace)

        # Card 3: Email Center (SMTP / Outbox + Email History)
        self.email_card = QFrame()
        self.email_card.setObjectName("surfaceCard")
        el = QVBoxLayout(self.email_card)
        el.setContentsMargins(22, 20, 22, 20)
        el.setSpacing(10)

        self.email_step = QLabel("03 / ЭЛЕКТРОНДЫҚ ПОШТА (SMTP / OUTBOX)")
        self.email_step.setObjectName("stepLabel")
        self.email_title = QLabel("Email хабарлама жіберу және пошта журналы")
        self.email_title.setObjectName("sectionTitle")
        el.addWidget(self.email_step)
        el.addWidget(self.email_title)

        self.email_feedback = FeedbackBanner()
        el.addWidget(self.email_feedback)

        email_row = QHBoxLayout()
        email_row.setSpacing(10)
        self.email_to_input = QLineEdit()
        self.email_to_input.setPlaceholderText("Алушы email (мысалы: user@example.com)")
        self.email_subj_input = QLineEdit()
        self.email_subj_input.setPlaceholderText("Хат тақырыбы (мысалы: ObalAi есебі)")
        self.email_msg_input = QLineEdit()
        self.email_msg_input.setPlaceholderText("Хат мәтіні...")
        self.send_email_btn = QPushButton("✉️ Жіберу")
        self.send_email_btn.setProperty("variant", "primary")
        self.send_email_btn.clicked.connect(self._send_email)
        email_row.addWidget(self.email_to_input, stretch=3)
        email_row.addWidget(self.email_subj_input, stretch=3)
        email_row.addWidget(self.email_msg_input, stretch=4)
        email_row.addWidget(self.send_email_btn)
        el.addLayout(email_row)

        self.email_logs_box = QVBoxLayout()
        self.email_logs_box.setSpacing(6)
        el.addLayout(self.email_logs_box)
        root.addWidget(self.email_card)

        self.footer = SiteFooter()
        root.addWidget(self.footer)
        root.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)

        page_wrap.addStretch(1)
        page_wrap.addWidget(content, stretch=100)
        page_wrap.addStretch(1)
        scroll.setWidget(page)
        outer.addWidget(scroll)

    def reset_state(self) -> None:
        self.full_name_input.clear()
        self.phone_input.clear()
        self.address_input.clear()
        self.cur_pw_input.clear()
        self.new_pw_input.clear()
        self.confirm_pw_input.clear()
        self.info_feedback.clear()
        self.pw_feedback.clear()

    def retranslate_ui(self) -> None:
        if self.back_btn is not None:
            self.back_btn.setText(t("back_to_catalog"))
        self.heading.setText(t("profile_title"))
        self.subtitle.setText(t("profile_subtitle"))
        self.gate_title.setText(t("profile_gate_title"))
        self.gate_msg.setText(t("profile_gate_msg"))
        self.gate_login_btn.setText(t("auth_submit_login"))
        self.info_step.setText(t("profile_step_info"))
        self.info_title.setText(t("profile_info_title"))
        self.lbl_name.setText(t("auth_full_name"))
        self.full_name_input.setPlaceholderText(t("auth_full_name_ph"))
        self.lbl_phone.setText(t("auth_phone"))
        self.phone_input.setPlaceholderText(t("auth_phone_ph"))
        self.lbl_addr.setText(t("profile_default_addr"))
        self.address_input.setPlaceholderText(t("profile_default_addr_ph"))
        self.save_profile_btn.setText(t("profile_save_btn"))
        self.pw_step.setText(t("profile_step_pw"))
        self.pw_title.setText(t("profile_pw_title"))
        self.lbl_cur_pw.setText(t("profile_cur_pw"))
        self.lbl_new_pw.setText(t("profile_new_pw"))
        self.lbl_confirm_pw.setText(t("profile_confirm_pw"))
        self.change_pw_btn.setText(t("profile_change_pw_btn"))
        self.footer.retranslate_ui()
        if self.api.user:
            self._populate_user(self.api.user)

    def _populate_user(self, user: dict) -> None:
        created = format_datetime(user["created_at"]) if user.get("created_at") else ""
        meta_parts = [user.get("email", ""), role_label(user.get("role"))]
        if created:
            meta_parts.append(t("profile_registered_at", dt=created))
        self.account_meta.setText(" · ".join(p for p in meta_parts if p))
        self.full_name_input.setText(user.get("full_name") or "")
        self.phone_input.setText(user.get("phone") or "")
        self.address_input.setText(user.get("default_delivery_address") or "")

    def refresh(self) -> None:
        signed_in = self.api.user is not None and bool(self.api.token)
        self.gate_card.setVisible(not signed_in)
        self.workspace.setVisible(signed_in)
        self.email_card.setVisible(signed_in)
        if not signed_in:
            return
        self.info_feedback.clear()
        self.pw_feedback.clear()
        self.email_feedback.clear()
        try:
            fresh = self.api.me()
        except ApiError as exc:
            self.info_feedback.set_message(translate_api_error(exc), "error")
            fresh = self.api.user
        if fresh:
            self._populate_user(fresh)
            if not self.email_to_input.text().strip():
                self.email_to_input.setText(fresh.get("email", ""))
        self._load_email_logs()

    def _clear_email_logs(self) -> None:
        while self.email_logs_box.count():
            item = self.email_logs_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _load_email_logs(self) -> None:
        self._clear_email_logs()
        try:
            logs = self.api.list_email_logs(limit=6)
        except ApiError:
            return
        if not logs:
            empty = QLabel("Жіберілген хаттар тарихы бос.")
            empty.setObjectName("mutedText")
            self.email_logs_box.addWidget(empty)
            return
        for row in logs:
            line = QLabel(
                f"✉️ [{row.get('delivery_mode')} · {row.get('status')}] "
                f"{row.get('recipient_email')} — {row.get('subject')} "
                f"({format_datetime(row['created_at'])})"
            )
            line.setObjectName("mutedText")
            line.setWordWrap(True)
            self.email_logs_box.addWidget(line)

    def _send_email(self) -> None:
        to_email = self.email_to_input.text().strip()
        subj = self.email_subj_input.text().strip() or "ObalAi хабарламасы"
        body = self.email_msg_input.text().strip()
        if "@" not in to_email or not body:
            self.email_feedback.set_message("Алушы email мен хат мәтінін толтырыңыз.", "error")
            return
        self.send_email_btn.setDisabled(True)
        try:
            res = self.api.send_custom_email(recipient_email=to_email, subject=subj, message=body)
        except ApiError as exc:
            self.send_email_btn.setDisabled(False)
            self.email_feedback.set_message(translate_api_error(exc), "error")
            return
        self.send_email_btn.setDisabled(False)
        self.email_msg_input.clear()
        self.email_feedback.set_message(
            f"Хат сәтті жіберілді ({res.get('delivery_mode')}, {res.get('recipient_email')}).",
            "success",
        )
        self._load_email_logs()

    def _save_profile(self) -> None:
        self.save_profile_btn.setDisabled(True)
        self.info_feedback.clear()
        try:
            updated = self.api.update_me(
                full_name=self.full_name_input.text().strip() or None,
                phone=self.phone_input.text().strip() or None,
                default_delivery_address=self.address_input.text().strip() or None,
            )
        except ApiError as exc:
            self.save_profile_btn.setDisabled(False)
            self.info_feedback.set_message(translate_api_error(exc), "error")
            return
        self.save_profile_btn.setDisabled(False)
        self._populate_user(updated)
        self.info_feedback.set_message(t("profile_saved_ok"), "success")
        self.on_profile_updated()

    def _change_password(self) -> None:
        cur = self.cur_pw_input.text()
        new = self.new_pw_input.text()
        conf = self.confirm_pw_input.text()
        if not cur or not new or not conf:
            self.pw_feedback.set_message(t("profile_pw_err_empty"), "error")
            return
        if len(new) < 8:
            self.pw_feedback.set_message(t("profile_pw_err_short"), "error")
            return
        if new != conf:
            self.pw_feedback.set_message(t("profile_pw_err_mismatch"), "error")
            return

        self.change_pw_btn.setDisabled(True)
        self.pw_feedback.clear()
        try:
            self.api.change_password(cur, new)
        except ApiError as exc:
            self.change_pw_btn.setDisabled(False)
            self.pw_feedback.set_message(translate_api_error(exc), "error")
            return

        self.change_pw_btn.setDisabled(False)
        self.cur_pw_input.clear()
        self.new_pw_input.clear()
        self.confirm_pw_input.clear()
        self.pw_feedback.set_message(t("profile_pw_changed_ok"), "success")
