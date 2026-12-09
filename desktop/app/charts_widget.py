"""Native PySide6 vector analytics charts and full-Unicode PDF/CSV export helpers."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPageLayout,
    QPageSize,
    QPainter,
    QPainterPath,
    QPdfWriter,
    QPen,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiError, ObalApiClient, translate_api_error
from .formatting import format_money, order_status_label, payment_method_label, payment_status_label, store_type_label
from .i18n import get_lang
from .widgets import FeedbackBanner


BRAND_DARK = QColor("#244a31")
BRAND_MID = QColor("#4f7a5b")
BRAND_SAGE = QColor("#bfd1be")
BRAND_LIME = QColor("#ddeb9b")
BRAND_ACCENT = QColor("#c66a2b")
GRID_COLOR = QColor("#e3e6dd")
TEXT_DARK = QColor("#1b2a1f")
TEXT_MUTED = QColor("#5d6b61")


class PriceComparisonBarChart(QWidget):
    """Grouped bar chart comparing Regular Price vs Discount Price with -XX% badges."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[dict[str, Any]] = []
        self.setMinimumHeight(255)

    def set_data(self, items: list[dict[str, Any]]) -> None:
        self._items = items[:6]
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#ffffff"))

        title = {
            "kk": "Бастапқы және жеңілдік бағасын салыстыру (₸)",
            "ru": "Сравнение обычной и скидочной цены (₸)",
            "en": "Regular vs Discount Price Comparison (₸)",
        }[get_lang()]
        p.setPen(TEXT_DARK)
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(14, 22, title)

        # Legend
        leg_reg = {"kk": "Бастапқы баға", "ru": "Обычная цена", "en": "Regular"}[get_lang()]
        leg_disc = {"kk": "Жеңілдік бағасы", "ru": "Со скидкой", "en": "Discount"}[get_lang()]
        p.setFont(QFont("Segoe UI", 8.5))
        p.fillRect(w - 235, 11, 11, 11, BRAND_SAGE)
        p.drawText(w - 219, 21, leg_reg)
        p.fillRect(w - 120, 11, 11, 11, BRAND_DARK)
        p.drawText(w - 104, 21, leg_disc)

        if not self._items:
            p.setPen(TEXT_MUTED)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Деректер жоқ / No data")
            p.end()
            return

        left, top, right, bottom = 54, 44, 18, 52
        plot_w = max(120, w - left - right)
        plot_h = max(80, h - top - bottom)
        max_val = max(float(it.get("regular_price", 0)) for it in self._items) or 1000.0
        max_val = max(max_val, 100.0) * 1.12

        # Gridlines
        p.setFont(QFont("Segoe UI", 8))
        for step in range(5):
            frac = step / 4.0
            y = top + plot_h - frac * plot_h
            p.setPen(QPen(GRID_COLOR, 1))
            p.drawLine(int(left), int(y), int(w - right), int(y))
            p.setPen(TEXT_MUTED)
            val_lbl = f"{int(max_val * frac):,}".replace(",", " ")
            p.drawText(4, int(y) + 4, left - 10, 14, Qt.AlignmentFlag.AlignRight, val_lbl)

        n = len(self._items)
        group_w = plot_w / n
        bar_w = max(14.0, min(28.0, group_w * 0.28))

        for i, it in enumerate(self._items):
            cx = left + group_w * i + group_w / 2.0
            reg = float(it.get("regular_price", 0))
            disc = float(it.get("discount_price", 0))
            pct = int(it.get("discount_percent", 0))

            reg_h = (reg / max_val) * plot_h
            disc_h = (disc / max_val) * plot_h

            r1 = QRectF(cx - bar_w - 2, top + plot_h - reg_h, bar_w, reg_h)
            r2 = QRectF(cx + 2, top + plot_h - disc_h, bar_w, disc_h)

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(BRAND_SAGE)
            p.drawRoundedRect(r1, 4, 4)
            p.setBrush(BRAND_DARK)
            p.drawRoundedRect(r2, 4, 4)

            # Discount pill above bars
            pill_rect = QRectF(cx - 22, min(r1.top(), r2.top()) - 18, 44, 15)
            p.setBrush(BRAND_LIME)
            p.drawRoundedRect(pill_rect, 6, 6)
            p.setPen(BRAND_DARK)
            p.setFont(QFont("Segoe UI", 7.5, QFont.Weight.Bold))
            p.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, f"-{pct}%")

            # X-axis label
            lbl = str(it.get("label", ""))
            if len(lbl) > 16:
                lbl = lbl[:15] + "…"
            p.setPen(TEXT_DARK)
            p.setFont(QFont("Segoe UI", 8))
            lbl_rect = QRectF(left + group_w * i + 2, top + plot_h + 6, group_w - 4, 38)
            p.drawText(lbl_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, lbl)

        p.end()


class StoreTypeGmvChart(QWidget):
    """Horizontal bar chart showing GMV (₸), orders, and avg discount per store type."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._rows: list[dict[str, Any]] = []
        self.setMinimumHeight(255)

    def set_data(self, rows: list[dict[str, Any]]) -> None:
        self._rows = sorted(rows, key=lambda r: (r.get("gmv_kzt", 0), r.get("active_batches", 0)), reverse=True)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#ffffff"))

        title = {
            "kk": "Мекеме түрлері бойынша айналым (GMV) және партиялар",
            "ru": "Оборот (GMV) и партии по типам заведений",
            "en": "GMV & Active Batches by Venue Type",
        }[get_lang()]
        p.setPen(TEXT_DARK)
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(14, 22, title)

        if not self._rows:
            p.setPen(TEXT_MUTED)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Деректер жоқ / No data")
            p.end()
            return

        left, top, right, bottom = 112, 42, 130, 16
        plot_w = max(80, w - left - right)
        use_gmv = any(float(r.get("gmv_kzt", 0)) > 0 for r in self._rows)
        max_val = max(float(r.get("gmv_kzt", 0) if use_gmv else r.get("active_batches", 0)) for r in self._rows) or 1.0

        row_h = min(36.0, max(26.0, (h - top - bottom) / max(1, len(self._rows))))
        colors = [BRAND_DARK, BRAND_MID, QColor("#6d9b76"), BRAND_ACCENT, QColor("#3e6f7a"), QColor("#7c8a62")]

        for idx, row in enumerate(self._rows[:6]):
            y = top + idx * row_h
            val = float(row.get("gmv_kzt", 0) if use_gmv else row.get("active_batches", 0))
            bar_len = max(6.0, (val / max_val) * plot_w) if val > 0 else 4.0

            p.setPen(TEXT_DARK)
            p.setFont(QFont("Segoe UI", 8.5, QFont.Weight.DemiBold))
            p.drawText(8, int(y), left - 14, int(row_h - 4), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, store_type_label(row.get("store_type")))

            bar_rect = QRectF(left, y + 5, bar_len, row_h - 14)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(colors[idx % len(colors)])
            p.drawRoundedRect(bar_rect, 5, 5)

            info = (
                f"{int(row.get('gmv_kzt', 0)):,} ₸ · {row.get('active_batches', 0)} п. (−{row.get('avg_discount_percent', 0):.0f}%)"
                .replace(",", " ")
            )
            p.setPen(TEXT_MUTED)
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(int(left + bar_len + 8), int(y), right + 40, int(row_h - 4), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, info)

        p.end()


class PriceHistoryLineChart(QWidget):
    """Line chart rendering PostgreSQL price_history discount price trajectory."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._points: list[dict[str, Any]] = []
        self.setMinimumHeight(210)

    def set_data(self, points: list[dict[str, Any]]) -> None:
        self._points = points[-12:]
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#ffffff"))

        title = {
            "kk": "Баға өзгерісінің динамикасы (PostgreSQL price_history)",
            "ru": "Динамика изменения скидочных цен (price_history)",
            "en": "Discount Price History Trend (price_history)",
        }[get_lang()]
        p.setPen(TEXT_DARK)
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(14, 22, title)

        if not self._points:
            empty_msg = {
                "kk": "Баға өзгерістері әлі тіркелмеген. Сатушы партия бағасын жаңартқанда график автоматты салынады.",
                "ru": "Изменений цен пока нет. График обновится автоматически после корректировки цены партии.",
                "en": "No price adjustments recorded yet. Update a batch price to plot the trend.",
            }[get_lang()]
            p.setPen(TEXT_MUTED)
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(QRectF(24, 42, w - 48, h - 56), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, empty_msg)
            p.end()
            return

        left, top, right, bottom = 58, 42, 24, 38
        plot_w = max(120, w - left - right)
        plot_h = max(70, h - top - bottom)

        all_prices = [float(pt.get("old_price", 0)) for pt in self._points] + [float(pt.get("new_price", 0)) for pt in self._points]
        min_v = min(all_prices) * 0.85
        max_v = max(all_prices) * 1.10
        span = max(1.0, max_v - min_v)

        p.setFont(QFont("Segoe UI", 8))
        for step in range(4):
            frac = step / 3.0
            y = top + plot_h - frac * plot_h
            p.setPen(QPen(GRID_COLOR, 1))
            p.drawLine(int(left), int(y), int(w - right), int(y))
            p.setPen(TEXT_MUTED)
            p.drawText(4, int(y) - 6, left - 10, 14, Qt.AlignmentFlag.AlignRight, f"{int(min_v + span * frac):,}".replace(",", " "))

        n = len(self._points)
        old_pts: list[QPointF] = []
        new_pts: list[QPointF] = []
        for idx, pt in enumerate(self._points):
            x = left + (plot_w * idx / max(1, n - 1)) if n > 1 else left + plot_w / 2.0
            y_old = top + plot_h - ((float(pt["old_price"]) - min_v) / span) * plot_h
            y_new = top + plot_h - ((float(pt["new_price"]) - min_v) / span) * plot_h
            old_pts.append(QPointF(x, y_old))
            new_pts.append(QPointF(x, y_new))

        def draw_series(pts: list[QPointF], color: QColor, dashed: bool = False) -> None:
            pen = QPen(color, 2.2)
            if dashed:
                pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            if len(pts) > 1:
                path = QPainterPath(pts[0])
                for pt in pts[1:]:
                    path.lineTo(pt)
                p.drawPath(path)
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            for pt in pts:
                p.drawEllipse(pt, 4.0, 4.0)

        draw_series(old_pts, BRAND_SAGE, dashed=True)
        draw_series(new_pts, BRAND_DARK, dashed=False)

        for idx, pt in enumerate(self._points):
            lbl = str(pt.get("product_name", ""))[:12]
            x = new_pts[idx].x()
            p.setPen(TEXT_MUTED)
            p.setFont(QFont("Segoe UI", 7.5))
            p.drawText(QRectF(x - 38, top + plot_h + 6, 76, 26), Qt.AlignmentFlag.AlignHCenter, lbl)

        p.end()


# ==================== UNICODE PDF EXPORT HELPERS ====================


def _render_html_to_pdf(html: str, file_path: str) -> None:
    writer = QPdfWriter(file_path)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(QMarginsF(16, 16, 16, 16), QPageLayout.Unit.Millimeter)
    writer.setResolution(150)
    doc = QTextDocument()
    doc.setDefaultFont(QFont("Segoe UI", 10))
    doc.setHtml(html)
    doc.print_(writer)


def export_order_receipt_pdf_unicode(order: dict[str, Any], file_path: str) -> None:
    """Export a full-Unicode Kazakh/Russian/English order receipt PDF using QPdfWriter."""
    code = f"OB-{str(order.get('id', '')).replace('-', '')[:8].upper()}"
    store = order.get("store") or {}
    items = order.get("items") or []
    rows_html = []
    for i, it in enumerate(items, start=1):
        name = escape(str(it.get("product_name") or (it.get("product") or {}).get("name") or "Өнім"))
        qty = escape(str(it.get("quantity", "1")))
        unit_p = escape(format_money(it.get("unit_price", 0)))
        line_p = escape(format_money(it.get("line_total", 0)))
        rows_html.append(
            f"<tr><td style='padding:6px;border-bottom:1px solid #d9e0da;'>{i}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;'>{name}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'>{qty}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'>{unit_p}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'><b>{line_p}</b></td></tr>"
        )
    html = f"""
    <html><body style="font-family:'Segoe UI',Arial,sans-serif;color:#1b2a1f;">
      <div style="background:#244a31;color:#ffffff;padding:16px 20px;border-radius:8px;">
        <h2 style="margin:0;">ObalAi — Тапсырыс чегі / Order Receipt</h2>
        <p style="margin:4px 0 0;font-size:12pt;">Код: <b>{escape(code)}</b></p>
      </div>
      <table style="width:100%;margin-top:14px;font-size:10pt;">
        <tr><td><b>Мекеме:</b> {escape(str(store.get('name', '')))} ({escape(store_type_label(store.get('store_type')))})</td>
            <td><b>Мәртебе:</b> {escape(order_status_label(order.get('status')))}</td></tr>
        <tr><td><b>Мекенжай:</b> {escape(str(store.get('city', '')))}, {escape(str(store.get('address', '')))}</td>
            <td><b>Төлем:</b> {escape(payment_method_label(order.get('payment_method')))} ({escape(payment_status_label(order.get('payment_status')))})</td></tr>
        <tr><td><b>Чек №:</b> {escape(str(order.get('payment_reference') or '—'))}</td>
            <td><b>Күні:</b> {escape(str(order.get('created_at', ''))[:19].replace('T', ' '))}</td></tr>
      </table>
      <h3 style="color:#244a31;margin-top:18px;">Тауарлар құрамы</h3>
      <table style="width:100%;border-collapse:collapse;font-size:10pt;">
        <tr style="background:#eef3ee;">
          <th style="padding:7px;text-align:left;">№</th>
          <th style="padding:7px;text-align:left;">Өнім</th>
          <th style="padding:7px;text-align:right;">Саны</th>
          <th style="padding:7px;text-align:right;">Бағасы</th>
          <th style="padding:7px;text-align:right;">Сомасы</th>
        </tr>
        {''.join(rows_html)}
      </table>
      <p style="text-align:right;font-size:11pt;margin-top:14px;">
        Жеткізу ақысы: <b>{escape(format_money(order.get('delivery_fee', 0)))}</b><br/>
        <span style="font-size:14pt;color:#244a31;">Барлығы: <b>{escape(format_money(order.get('total_amount', 0)))}</b></span>
      </p>
      <hr style="border:none;border-top:1px solid #d9e0da;margin-top:20px;"/>
      <p style="color:#5d6b61;font-size:9pt;">ObalAi платформасы — тағам ысырабын азайту жүйесі (PostgreSQL).</p>
    </body></html>
    """
    _render_html_to_pdf(html, file_path)


def export_analytics_pdf_unicode(analytics: dict[str, Any], file_path: str) -> None:
    """Export a full-Unicode Kazakh analytics summary report PDF using QPdfWriter."""
    st_rows = []
    for st in analytics.get("by_store_type", []):
        st_rows.append(
            f"<tr><td style='padding:6px;border-bottom:1px solid #d9e0da;'>{escape(store_type_label(st.get('store_type')))}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'>{st.get('active_batches', 0)}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'>−{st.get('avg_discount_percent', 0):.1f}%</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'>{st.get('orders_count', 0)}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #d9e0da;text-align:right;'><b>{escape(format_money(st.get('gmv_kzt', 0)))}</b></td></tr>"
        )
    html = f"""
    <html><body style="font-family:'Segoe UI',Arial,sans-serif;color:#1b2a1f;">
      <div style="background:#244a31;color:#ffffff;padding:16px 20px;border-radius:8px;">
        <h2 style="margin:0;">ObalAi — Аналитикалық есеп (PDF)</h2>
        <p style="margin:4px 0 0;">Күні: {escape(str(analytics.get('generated_at', ''))[:19].replace('T', ' '))} UTC · Деңгейі: {escape(str(analytics.get('scope', 'platform')))}</p>
      </div>
      <table style="width:100%;margin-top:14px;border-collapse:collapse;">
        <tr>
          <td style="padding:10px;background:#f7f5ee;border:1px solid #d9e0da;"><b>Белсенді партиялар</b><br/><span style="font-size:15pt;color:#244a31;">{analytics.get('total_active_batches', 0)}</span></td>
          <td style="padding:10px;background:#f7f5ee;border:1px solid #d9e0da;"><b>Барлық тапсырыс</b><br/><span style="font-size:15pt;color:#244a31;">{analytics.get('total_orders', 0)}</span></td>
          <td style="padding:10px;background:#f7f5ee;border:1px solid #d9e0da;"><b>Жалпы айналым (GMV)</b><br/><span style="font-size:15pt;color:#244a31;">{escape(format_money(analytics.get('total_gmv_kzt', 0)))}</span></td>
          <td style="padding:10px;background:#f7f5ee;border:1px solid #d9e0da;"><b>Сатып алушы үнемі</b><br/><span style="font-size:15pt;color:#244a31;">{escape(format_money(analytics.get('total_estimated_savings_kzt', 0)))}</span></td>
        </tr>
      </table>
      <h3 style="color:#244a31;margin-top:18px;">Мекеме түрлері бойынша көрсеткіштер</h3>
      <table style="width:100%;border-collapse:collapse;font-size:10pt;">
        <tr style="background:#eef3ee;">
          <th style="padding:7px;text-align:left;">Мекеме түрі</th>
          <th style="padding:7px;text-align:right;">Партия</th>
          <th style="padding:7px;text-align:right;">Орташа жеңілдік</th>
          <th style="padding:7px;text-align:right;">Тапсырыс</th>
          <th style="padding:7px;text-align:right;">GMV</th>
        </tr>
        {''.join(st_rows)}
      </table>
    </body></html>
    """
    _render_html_to_pdf(html, file_path)


class AnalyticsDashboardPanel(QWidget):
    """Combined PySide6 Charts + CSV/PDF Export + Email Summary panel."""

    def __init__(self, api: ObalApiClient, *, scope: str = "platform", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self.scope = scope
        self.analytics: dict[str, Any] | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 6, 0, 6)
        root.setSpacing(12)

        # Action bar: CSV/PDF Export + Email report
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.export_orders_csv_btn = QPushButton("📊 Тапсырыстар CSV")
        self.export_orders_csv_btn.clicked.connect(lambda: self._export_csv("/api/export/orders.csv", "obalai_orders.csv"))
        self.export_batches_csv_btn = QPushButton("📊 Партиялар CSV")
        self.export_batches_csv_btn.clicked.connect(lambda: self._export_csv("/api/export/batches.csv", "obalai_batches.csv"))
        self.export_pdf_btn = QPushButton("📄 Есепті PDF сақтау")
        self.export_pdf_btn.setProperty("variant", "primary")
        self.export_pdf_btn.clicked.connect(self._export_pdf)
        self.email_report_btn = QPushButton("✉️ Есепті Email-ге жіберу")
        self.email_report_btn.clicked.connect(self._email_summary)
        bar.addWidget(self.export_orders_csv_btn)
        bar.addWidget(self.export_batches_csv_btn)
        bar.addWidget(self.export_pdf_btn)
        bar.addWidget(self.email_report_btn)
        bar.addStretch(1)
        root.addLayout(bar)

        self.feedback = FeedbackBanner()
        root.addWidget(self.feedback)

        # Charts row (2 side-by-side)
        row = QHBoxLayout()
        row.setSpacing(12)
        c1 = QFrame()
        c1.setObjectName("surfaceCard")
        c1l = QVBoxLayout(c1)
        c1l.setContentsMargins(10, 10, 10, 10)
        self.price_chart = PriceComparisonBarChart()
        c1l.addWidget(self.price_chart)

        c2 = QFrame()
        c2.setObjectName("surfaceCard")
        c2l = QVBoxLayout(c2)
        c2l.setContentsMargins(10, 10, 10, 10)
        self.store_chart = StoreTypeGmvChart()
        c2l.addWidget(self.store_chart)

        row.addWidget(c1, stretch=11)
        row.addWidget(c2, stretch=10)
        root.addLayout(row)

        # Price history line chart
        c3 = QFrame()
        c3.setObjectName("surfaceCard")
        c3l = QVBoxLayout(c3)
        c3l.setContentsMargins(10, 10, 10, 10)
        self.history_chart = PriceHistoryLineChart()
        c3l.addWidget(self.history_chart)
        root.addWidget(c3)

    def refresh(self) -> None:
        try:
            data = self.api.get_analytics(scope=self.scope)
        except ApiError as exc:
            self.feedback.set_message(translate_api_error(exc), "error")
            return
        self.analytics = data
        self.price_chart.set_data(data.get("price_comparison", []))
        self.store_chart.set_data(data.get("by_store_type", []))
        self.history_chart.set_data(data.get("price_history", []))

    def _export_csv(self, endpoint: str, default_name: str) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "CSV сақтау", default_name, "CSV Files (*.csv)")
        if not path:
            return
        try:
            data = self.api.download_bytes(endpoint)
            Path(path).write_bytes(data)
            self.feedback.set_message(f"CSV файлы сәтті сақталды: {Path(path).name}", "success")
        except (ApiError, OSError) as exc:
            self.feedback.set_message(str(exc), "error")

    def _export_pdf(self) -> None:
        if self.analytics is None:
            self.refresh()
        if self.analytics is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "PDF сақтау", "obalai_analytics_report.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            export_analytics_pdf_unicode(self.analytics, path)
            self.feedback.set_message(f"PDF есебі сәтті сақталды: {Path(path).name}", "success")
        except OSError as exc:
            self.feedback.set_message(str(exc), "error")

    def _email_summary(self) -> None:
        if self.analytics is None:
            self.refresh()
        if self.analytics is None or not self.api.user:
            return
        recipient = self.api.user.get("email", "")
        msg = (
            f"ObalAi аналитикалық есебі ({self.analytics.get('scope')}):\n"
            f"- Белсенді партиялар: {self.analytics.get('total_active_batches')}\n"
            f"- Барлық тапсырыс: {self.analytics.get('total_orders')}\n"
            f"- GMV: {format_money(self.analytics.get('total_gmv_kzt', 0))}\n"
            f"- Үнемдеу: {format_money(self.analytics.get('total_estimated_savings_kzt', 0))}"
        )
        try:
            log = self.api.send_custom_email(
                recipient_email=recipient,
                subject="ObalAi — Платформа аналитикасы есебі",
                message=msg,
                email_type="analytics_report",
            )
            self.feedback.set_message(
                f"Есеп {recipient} поштасына жіберілді (режим: {log.get('delivery_mode')}).",
                "success",
            )
        except ApiError as exc:
            self.feedback.set_message(translate_api_error(exc), "error")
