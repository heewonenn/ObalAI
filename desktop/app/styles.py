APP_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #f7f5ee;
    color: #232e23;
    font-family: "Segoe UI", system-ui, sans-serif;
    font-size: 14px;
}

QWidget {
    color: #232e23;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

QScrollArea > QWidget > QWidget {
    background-color: transparent;
}

/* Header */
QFrame#headerBar {
    background-color: #f7f5ee;
    border-bottom: 1px solid #d9dacb;
}

QLabel#sessionBadge {
    color: #565f52;
    background-color: #efede0;
    border: 1px solid #d9dacb;
    border-radius: 16px;
    padding: 5px 12px;
    font-size: 12px;
}

QComboBox#langCombo {
    background-color: #fdfcf8;
    border: 1px solid #c6cbb9;
    border-radius: 14px;
    padding: 4px 10px;
    min-height: 22px;
    font-size: 12px;
    font-weight: 700;
    color: #244a31;
}

/* Hero Banner */
QFrame#heroCard {
    background-color: #ecefdf;
    border: 1px solid #d8dac9;
    border-radius: 22px;
}

QLabel#eyebrowLabel {
    color: #244a31;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.5px;
}

QLabel#eyebrowDot {
    background-color: #54723e;
    border-radius: 4px;
}

QLabel#heroTitle {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 38px;
    color: #232e23;
}

QLabel#heroDescription {
    color: #565f52;
    font-size: 15px;
}

/* Section & Card Typography */
QLabel#pageTitle {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 32px;
    color: #232e23;
}

QLabel#sectionTitle {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 22px;
    color: #232e23;
}

QLabel#dialogTitle {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 28px;
    color: #232e23;
}

QLabel#stepLabel {
    color: #244a31;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.2px;
}

QLabel#mutedText {
    color: #565f52;
    font-size: 13px;
}

QLabel#productTitle {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 20px;
    color: #232e23;
}

QLabel#priceLabel {
    font-size: 21px;
    font-weight: 700;
    color: #244a31;
}

QLabel#oldPriceLabel {
    font-size: 14px;
    color: #565f52;
    text-decoration: line-through;
}

QLabel#discountBadge {
    background-color: #ddeb9b;
    color: #2e4829;
    border-radius: 11px;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#venueBadge {
    background-color: #eef3e3;
    color: #244a31;
    border: 1px solid #c9d5b6;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#categoryBadge {
    background-color: #f0eee3;
    color: #565f52;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#expiryPill {
    background-color: #eef0e5;
    color: #3f4f3c;
    border-radius: 10px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#expiryPill[urgency="urgent"] {
    background-color: #f6e0da;
    color: #8e372d;
}

QLabel#expiryPill[urgency="soon"] {
    background-color: #f2ebd0;
    color: #6c5619;
}

QLabel#paymentPill {
    background-color: #efede0;
    color: #565f52;
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#paymentPill[payStatus="paid_sandbox"] {
    background-color: #e2ebd7;
    color: #183a25;
}

QLabel#paymentPill[payStatus="refunded"] {
    background-color: #dce9ef;
    color: #1f5261;
}

QLabel#riskBadge {
    background-color: #e2ebd7;
    color: #183a25;
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#riskBadge[risk="high"] {
    background-color: #f5dfda;
    color: #8e372d;
}

QLabel#riskBadge[risk="medium"] {
    background-color: #ece8cd;
    color: #544822;
}

QLabel#unitBadge {
    color: #244a31;
    font-size: 13px;
    font-weight: 700;
}

QLabel#formSymbol {
    background-color: #ddeb9b;
    color: #244a31;
    border-radius: 10px;
    font-size: 19px;
    font-weight: 700;
}

/* Surfaces */
QFrame#surfaceCard {
    background-color: #fdfcf8;
    border: 1px solid #d9dacb;
    border-radius: 18px;
}

QFrame#storeSummary {
    background-color: #edf0e3;
    border: 1px solid #d5dbc7;
    border-radius: 12px;
}

QFrame#cartStoreGroup {
    background-color: #f4f5ec;
    border: 1px solid #d5dbc7;
    border-radius: 14px;
}

QFrame#kpiCard {
    background-color: #fdfcf8;
    border: 1px solid #d5dcc7;
    border-radius: 14px;
}

QLabel#kpiValue {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 24px;
    font-weight: 700;
    color: #244a31;
}

QLabel#kpiLabel {
    color: #565f52;
    font-size: 12px;
    font-weight: 600;
}

QFrame#productCard {
    background-color: #fdfcf8;
    border: 1px solid #d9dacb;
    border-radius: 16px;
}

QFrame#productCardHeader {
    background-color: #e8edda;
    border-bottom: 1px solid #d9dacb;
}

QFrame#emptyStateCard {
    background-color: #f0f1e7;
    border: 1px dashed #c7cdbb;
    border-radius: 17px;
}

QFrame#orderCard {
    background-color: #fdfcf8;
    border: 1px solid #d9dacb;
    border-radius: 14px;
}

QFrame#siteFooter {
    border-top: 1px solid #d9dacb;
    background-color: transparent;
}

/* Feedback Banners */
QFrame#feedbackBanner {
    background-color: #eef0e5;
    border: 1px solid #d9dacb;
    border-radius: 10px;
}

QFrame#feedbackBanner[tone="success"] {
    background-color: #e9efdd;
    border-color: #c2d4a5;
}

QFrame#feedbackBanner[tone="error"] {
    background-color: #f7eae5;
    border-color: #dfb0a3;
}

QLabel#feedbackLabel {
    color: #565f52;
    font-size: 14px;
}

QLabel#feedbackLabel[tone="success"] {
    color: #183a25;
    font-weight: 600;
}

QLabel#feedbackLabel[tone="error"] {
    color: #8e372d;
    font-weight: 600;
}

QLabel#statusPill {
    background-color: #efede0;
    color: #565f52;
    border-radius: 12px;
    padding: 4px 11px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#statusPill[orderStatus="reserved"] {
    background-color: #ece8cd;
    color: #544822;
}

QLabel#statusPill[orderStatus="accepted"] {
    background-color: #e2ebd7;
    color: #183a25;
}

QLabel#statusPill[orderStatus="ready"] {
    background-color: #dce9ef;
    color: #1f5261;
}

QLabel#statusPill[orderStatus="completed"] {
    background-color: #e2ebd7;
    color: #183a25;
}

QLabel#statusPill[orderStatus="rejected"], QLabel#statusPill[orderStatus="cancelled"] {
    background-color: #f5dfda;
    color: #8e372d;
}

QLabel#statusPill[batchStatus="active"] {
    background-color: #e2ebd7;
    color: #183a25;
}

QLabel#statusPill[batchStatus="paused"] {
    background-color: #ece8cd;
    color: #544822;
}

QLabel#statusPill[batchStatus="sold_out"], QLabel#statusPill[batchStatus="expired"] {
    background-color: #f5dfda;
    color: #8e372d;
}

QLabel#sellerBookingHint {
    background-color: #f0f1e7;
    border: 1px solid #d9dacb;
    border-radius: 10px;
    color: #565f52;
    padding: 8px 10px;
    font-size: 12px;
}

/* Form Inputs */
QLineEdit, QPlainTextEdit, QComboBox, QDoubleSpinBox, QDateTimeEdit {
    background-color: #fffefa;
    border: 1px solid #cbd0bf;
    border-radius: 10px;
    padding: 7px 11px;
    min-height: 22px;
    selection-background-color: #244a31;
}

QLineEdit#searchInput {
    border-radius: 20px;
    padding: 8px 16px;
    min-height: 24px;
    background-color: #fdfcf8;
    border: 1px solid #c6cbb9;
}

QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QDateTimeEdit:focus {
    border: 2px solid #244a31;
}

/* Pill Buttons */
QPushButton {
    border-radius: 18px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 700;
    border: 1px solid #adb9a9;
    background-color: transparent;
    color: #244a31;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #e9eddf;
    border-color: #244a31;
}

QPushButton:disabled {
    color: #8b9488;
    background-color: #efefe9;
    border-color: #d8ddd0;
}

QPushButton[variant="primary"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ffffff;
}

QPushButton[variant="primary"]:hover {
    background-color: #183a25;
    border-color: #183a25;
}

QPushButton[variant="primary"]:disabled {
    background-color: #8da292;
    border-color: #8da292;
    color: #f4f6f2;
}

QPushButton[variant="dark"] {
    background-color: #232e23;
    border-color: #232e23;
    color: #ffffff;
}

QPushButton[variant="dark"]:hover {
    background-color: #244a31;
    border-color: #244a31;
}

QPushButton[variant="danger"] {
    background-color: #f7eae5;
    border-color: #d69d8e;
    color: #8e372d;
}

QPushButton[variant="danger"]:hover {
    background-color: #edd0c7;
    border-color: #8e372d;
}

QPushButton[variant="nav"] {
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    color: #565f52;
    padding: 12px 4px;
    font-weight: 600;
}

QPushButton[variant="nav"]:hover {
    color: #244a31;
    border-bottom: 2px solid #244a31;
    background-color: transparent;
}

QPushButton[variant="nav"][active="true"] {
    color: #244a31;
    border-bottom: 2px solid #244a31;
    font-weight: 700;
}

QPushButton[variant="link"] {
    background-color: transparent;
    border: none;
    color: #244a31;
    padding: 6px 10px;
    font-weight: 700;
}

QPushButton[variant="link"]:hover {
    color: #183a25;
    text-decoration: underline;
    background-color: transparent;
}

QPushButton#aiNavButton {
    background-color: #ddeb9b;
    border: 1px solid #b2c868;
    color: #183a25;
    border-radius: 18px;
    padding: 7px 14px;
    font-weight: 700;
}

QPushButton#aiNavButton:hover {
    background-color: #cee07d;
    border-color: #244a31;
}

QPushButton#venueChip {
    background-color: #fdfcf8;
    border: 1px solid #cfd4c3;
    border-radius: 16px;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 600;
    color: #3f4f3c;
    min-height: 18px;
}

QPushButton#venueChip:hover {
    background-color: #e8edda;
    border-color: #244a31;
}

QPushButton#venueChip[active="true"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ffffff;
    font-weight: 700;
}

QPushButton#promptChip {
    background-color: #eef3e3;
    border: 1px solid #c9d5b6;
    border-radius: 14px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    color: #244a31;
    text-align: left;
}

QPushButton#promptChip:hover {
    background-color: #ddeb9b;
    border-color: #244a31;
}

QPushButton#iconPillButton {
    border-radius: 20px;
    padding: 0px;
    font-size: 18px;
    font-weight: 700;
}

QFrame#filterBar {
    background-color: #fdfcf8;
    border: 1px solid #d9dacb;
    border-radius: 16px;
}

QFrame#compareBar {
    background-color: #e8edda;
    border: 1px solid #c3d0b0;
    border-radius: 14px;
}

QPushButton#favButton {
    border-radius: 14px;
    padding: 2px 8px;
    min-height: 24px;
    border: 1px solid #c3cdb9;
    background-color: #fdfcf8;
    color: #565f52;
    font-size: 14px;
}

QPushButton#favButton[saved="true"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ddeb9b;
}

QPushButton#cardSecondaryBtn {
    border-radius: 14px;
    padding: 6px 10px;
    min-height: 18px;
    font-size: 12px;
    font-weight: 600;
    border: 1px solid #c6cdb9;
    background-color: #f7f5ee;
    color: #244a31;
}

QPushButton#cardSecondaryBtn:hover {
    background-color: #e8edda;
    border-color: #244a31;
}

QPushButton#cardSecondaryBtn[selected="true"] {
    background-color: #ddeb9b;
    border-color: #244a31;
    color: #183a25;
}

QPushButton#favoritesFilterBtn[checked="true"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ddeb9b;
}

QLabel#wsmRankBadge {
    background-color: #e8edda;
    color: #244a31;
    border-radius: 11px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 700;
}

QLabel#wsmRankBadge[top="true"] {
    background-color: #244a31;
    color: #ddeb9b;
}

QLabel#wsmScoreLabel {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 24px;
    color: #244a31;
    font-weight: 700;
}

QFrame#aiPanel {
    background-color: #eef3e3;
    border: 1px solid #c9d5b6;
    border-radius: 18px;
}

QFrame#categoryCatalogBox {
    background-color: #fdfcf8;
    border: 1px solid #d9dacb;
    border-radius: 16px;
}

QLabel#categoryCatalogHeading {
    color: #244a31;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QPushButton#categoryChip {
    background-color: #f4f5ec;
    border: 1px solid #d5dcc7;
    color: #232e23;
    border-radius: 12px;
    padding: 8px 12px;
    font-size: 13px;
    font-weight: 600;
    text-align: left;
}

QPushButton#categoryChip:hover {
    background-color: #e8edda;
    border-color: #244a31;
}

QPushButton#categoryChip[active="true"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ffffff;
    font-weight: 700;
}

QFrame#aiCard {
    background-color: #fdfcf8;
    border: 1px solid #d5dcc7;
    border-radius: 14px;
}

QLabel#aiBadge {
    background-color: #244a31;
    color: #ddeb9b;
    border-radius: 10px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#stepperChip {
    background-color: #efede0;
    color: #565f52;
    border: 1px solid #d9dacb;
    border-radius: 14px;
    padding: 5px 14px;
    font-size: 13px;
    font-weight: 600;
}

QLabel#stepperChip[active="true"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ffffff;
    font-weight: 700;
}

QLabel#stepperChip[done="true"] {
    background-color: #e2ebd7;
    border-color: #b7cca0;
    color: #183a25;
}

QLabel#savingsText {
    color: #183a25;
    font-weight: 700;
}

QLabel#pickupCodeLabel {
    font-family: "Consolas", "Courier New", monospace;
    font-size: 20px;
    font-weight: 700;
    color: #244a31;
    letter-spacing: 2px;
}

QFrame#optionCard {
    background-color: #fdfcf8;
    border: 1px solid #d2d7c6;
    border-radius: 12px;
}

QFrame#optionCard[disabledOption="true"] {
    background-color: #f2f1e8;
    border-style: dashed;
}

QPushButton#cartNavButton {
    background-color: #eef3e3;
    border: 1px solid #c3d0b0;
    color: #244a31;
    border-radius: 18px;
    padding: 7px 14px;
    font-weight: 700;
}

QPushButton#cartNavButton:hover {
    background-color: #e2ebd7;
    border-color: #244a31;
}

QPushButton#cartNavButton[active="true"] {
    background-color: #244a31;
    border-color: #244a31;
    color: #ffffff;
}

/* Tabs (Admin Panel) */
QTabWidget::pane {
    border: 1px solid #d9dacb;
    border-radius: 14px;
    background-color: #fdfcf8;
    padding: 12px;
}

QTabBar::tab {
    background-color: #efede0;
    border: 1px solid #d9dacb;
    border-bottom: none;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    padding: 8px 18px;
    margin-right: 4px;
    font-weight: 600;
    color: #565f52;
}

QTabBar::tab:selected {
    background-color: #244a31;
    color: #ffffff;
    border-color: #244a31;
}

/* Scrollbar polish */
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
}

QScrollBar::handle:vertical {
    background: #c8cebd;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #a5b19b;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""
