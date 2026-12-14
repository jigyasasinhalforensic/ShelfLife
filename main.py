import sys
import os
import subprocess
from datetime import datetime, date, timedelta
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QFrame,
    QScrollArea,
    QStackedWidget,
    QDialog,
    QFileDialog,
    QMessageBox,
    QProgressBar,
    QGraphicsDropShadowEffect,
)
from dotenv import load_dotenv, set_key

from backend.database import (
    BASE_DIR,
    init_db,
    create_product,
    list_products,
    get_product,
    delete_product,
    create_subscription,
    list_subscriptions,
    renew_subscription,
    delete_subscription,
)
from backend.extractor import save_uploaded_receipt, extract_receipt_data
from backend.exporter import generate_warranty_claim_pdf, export_all_to_csv
from backend.notifier import get_urgent_alerts, send_startup_toast

load_dotenv()
ENV_PATH = BASE_DIR / ".env"

APP_STYLESHEET = """
QMainWindow {
    background-color: #F4F6FB;
}
QWidget {
    font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
    color: #0F172A;
}

/* Sidebar */
#Sidebar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0F172A, stop:1 #1E1B4B);
    border-right: 1px solid #1E293B;
}
#BrandTitle {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 800;
}
#BrandSub {
    color: #94A3B8;
    font-size: 12px;
}
#NavSectionLabel {
    color: #64748B;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}
QPushButton#NavBtn {
    background-color: transparent;
    color: #CBD5E1;
    border: none;
    border-radius: 10px;
    padding: 12px 14px;
    text-align: left;
    font-size: 13.5px;
    font-weight: 600;
}
QPushButton#NavBtn:hover {
    background-color: rgba(255, 255, 255, 0.08);
    color: #FFFFFF;
}
QPushButton#NavBtn[active="true"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #6366F1);
    color: #FFFFFF;
}
QPushButton#SideUtilBtn {
    background-color: rgba(255, 255, 255, 0.08);
    color: #E2E8F0;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 10px 12px;
    text-align: left;
    font-size: 12.5px;
    font-weight: 600;
}
QPushButton#SideUtilBtn:hover {
    background-color: rgba(255, 255, 255, 0.16);
}

/* Header & Primary Buttons */
#PageTitle {
    font-size: 24px;
    font-weight: 800;
    color: #0F172A;
}
#PageSub {
    font-size: 13.5px;
    color: #64748B;
}
QPushButton#PrimaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #7C3AED);
    color: #FFFFFF;
    border: none;
    border-radius: 11px;
    padding: 11px 20px;
    font-size: 13.5px;
    font-weight: 700;
}
QPushButton#PrimaryBtn:hover {
    background: #4338CA;
}
QPushButton#SecondaryBtn {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 8px 14px;
    font-size: 12.5px;
    font-weight: 700;
}
QPushButton#SecondaryBtn:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}
QPushButton#CardActionPrimary {
    background-color: #EEF2FF;
    color: #4F46E5;
    border: none;
    border-radius: 8px;
    padding: 7px 13px;
    font-size: 12.5px;
    font-weight: 700;
}
QPushButton#CardActionPrimary:hover {
    background-color: #4F46E5;
    color: #FFFFFF;
}
QPushButton#DangerBtn {
    background-color: #FFF1F2;
    color: #E11D48;
    border: 1px solid #FECDD3;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 12.5px;
    font-weight: 700;
}
QPushButton#DangerBtn:hover {
    background-color: #FFE4E6;
}

/* Stat Cards */
#StatCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
}
#StatLabel {
    color: #64748B;
    font-size: 11.5px;
    font-weight: 700;
}
#StatValue {
    color: #0F172A;
    font-size: 22px;
    font-weight: 800;
}

/* Alert Banner */
#AlertBanner {
    background-color: #FFFBEB;
    border: 1px solid #FCD34D;
    border-radius: 12px;
}

/* Inputs */
QLineEdit, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 13px;
    color: #0F172A;
}
QLineEdit:focus, QComboBox:focus {
    border: 2px solid #4F46E5;
}

/* Item Cards */
#VaultCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
}
#SpecBox {
    background-color: #F8FAFC;
    border: 1px solid #F1F5F9;
    border-radius: 12px;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
"""


def add_card_shadow(widget: QWidget) -> None:
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(20)
    shadow.setXOffset(0)
    shadow.setYOffset(4)
    shadow.setColor(QColor(15, 23, 42, 16))
    widget.setGraphicsEffect(shadow)


def open_in_windows(target: Path) -> None:
    try:
        os.startfile(str(target))
    except Exception:
        subprocess.Popen(["explorer", str(target)])


class ReceiptScanWorker(QThread):
    finished_scan = Signal(dict)
    failed_scan = Signal(str, str)

    def __init__(self, file_path: Path):
        super().__init__()
        self.file_path = file_path

    def run(self):
        try:
            data = extract_receipt_data(self.file_path)
            self.finished_scan.emit(data)
        except Exception as exc:
            rel_path = str(self.file_path.relative_to(BASE_DIR))
            self.failed_scan.emit(str(exc), rel_path)


class ApiKeyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gemini AI Key Setup")
        self.setFixedWidth(430)
        self.setStyleSheet("background-color: #FFFFFF;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Gemini AI Receipt Scanner")
        title.setStyleSheet("font-size: 18px; font-weight: 800;")
        desc = QLabel(
            "Paste your free Google Gemini API key below to auto-scan receipt photos and PDFs. Saved locally in .env."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #475569; font-size: 13px;")

        self.key_input = QLineEdit()
        self.key_input.setEchoMode(QLineEdit.Password)
        self.key_input.setPlaceholderText("AIzaSy...")
        existing = os.getenv("GEMINI_API_KEY", "").strip()
        if existing and existing != "your_google_gemini_api_key_here":
            self.key_input.setText(existing)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("Save Key")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self.save_key)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)

        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addWidget(self.key_input)
        layout.addLayout(btn_row)

    def save_key(self):
        val = self.key_input.text().strip()
        if not val:
            QMessageBox.warning(self, "Empty Key", "Please paste a valid Gemini API key.")
            return
        if not ENV_PATH.exists():
            ENV_PATH.write_text("", encoding="utf-8")
        set_key(str(ENV_PATH), "GEMINI_API_KEY", val)
        os.environ["GEMINI_API_KEY"] = val
        self.accept()


class AddItemDialog(QDialog):
    def __init__(self, default_mode: str = "product", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add to ShelfLife")
        self.setFixedWidth(560)
        self.setStyleSheet("background-color: #FFFFFF;")
        self.receipt_rel_path = ""
        self.worker = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        header = QLabel("Add Product or Subscription")
        header.setStyleSheet("font-size: 19px; font-weight: 800;")
        layout.addWidget(header)

        # AI Scan Box
        scan_box = QFrame()
        scan_box.setStyleSheet(
            "background-color: #EEF2FF; border: 2px dashed #818CF8; border-radius: 14px;"
        )
        scan_layout = QVBoxLayout(scan_box)
        scan_layout.setContentsMargins(16, 14, 16, 14)
        scan_layout.setSpacing(6)

        scan_title = QLabel("Auto-Fill from Receipt Photo or PDF")
        scan_title.setStyleSheet("font-weight: 800; font-size: 13.5px; color: #312E81; border: none;")
        scan_title.setAlignment(Qt.AlignCenter)

        self.scan_status = QLabel("Supports JPG, PNG, WEBP, or PDF — or type manually below")
        self.scan_status.setStyleSheet("font-size: 12px; color: #4F46E5; border: none;")
        self.scan_status.setAlignment(Qt.AlignCenter)

        browse_btn = QPushButton("Choose Receipt File to Scan")
        browse_btn.setObjectName("PrimaryBtn")
        browse_btn.clicked.connect(self.pick_and_scan_receipt)

        scan_layout.addWidget(scan_title)
        scan_layout.addWidget(self.scan_status)
        scan_layout.addWidget(browse_btn, alignment=Qt.AlignCenter)
        layout.addWidget(scan_box)

        # Mode Switcher
        switch_row = QHBoxLayout()
        self.btn_mode_prod = QPushButton("Physical Product / Warranty")
        self.btn_mode_sub = QPushButton("Subscription / Free Trial")
        self.btn_mode_prod.clicked.connect(lambda: self.set_mode("product"))
        self.btn_mode_sub.clicked.connect(lambda: self.set_mode("subscription"))
        switch_row.addWidget(self.btn_mode_prod)
        switch_row.addWidget(self.btn_mode_sub)
        layout.addLayout(switch_row)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_product_form())
        self.stack.addWidget(self._build_subscription_form())
        layout.addWidget(self.stack)

        # Save / Cancel Footer
        footer = QHBoxLayout()
        footer.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)

        self.save_btn = QPushButton("Save to Vault")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.clicked.connect(self.save_entry)

        footer.addWidget(cancel_btn)
        footer.addWidget(self.save_btn)
        layout.addLayout(footer)

        self.set_mode(default_mode)

    def set_mode(self, mode: str):
        self.current_mode = mode
        active_css = (
            "background-color: #EEF2FF; color: #4F46E5; border: 1.5px solid #4F46E5; "
            "border-radius: 9px; padding: 9px; font-weight: 700;"
        )
        inactive_css = (
            "background-color: #F8FAFC; color: #64748B; border: 1px solid #E2E8F0; "
            "border-radius: 9px; padding: 9px; font-weight: 600;"
        )
        if mode == "product":
            self.btn_mode_prod.setStyleSheet(active_css)
            self.btn_mode_sub.setStyleSheet(inactive_css)
            self.stack.setCurrentIndex(0)
        else:
            self.btn_mode_sub.setStyleSheet(active_css)
            self.btn_mode_prod.setStyleSheet(inactive_css)
            self.stack.setCurrentIndex(1)

    def _build_product_form(self) -> QWidget:
        w = QWidget()
        grid = QGridLayout(w)
        grid.setContentsMargins(0, 6, 0, 0)
        grid.setSpacing(10)

        today_str = date.today().strftime("%Y-%m-%d")
        return_str = (date.today() + timedelta(days=7)).strftime("%Y-%m-%d")

        self.p_name = QLineEdit()
        self.p_name.setPlaceholderText("e.g., Sony WH-1000XM5")

        self.p_cat = QComboBox()
        self.p_cat.addItems(["Electronics", "Appliance", "Fashion", "Home", "Other"])

        self.p_vendor = QLineEdit()
        self.p_vendor.setPlaceholderText("e.g., Amazon, Croma")

        self.p_date = QLineEdit(today_str)
        self.p_price = QLineEdit("0")
        self.p_currency = QLineEdit("INR")
        self.p_warranty = QLineEdit("12")
        self.p_return = QLineEdit(return_str)
        self.p_serial = QLineEdit()
        self.p_serial.setPlaceholderText("Optional serial or IMEI")
        self.p_notes = QLineEdit()
        self.p_notes.setPlaceholderText("Optional notes or order ID")

        fields = [
            ("Product Name *", self.p_name, 0, 0),
            ("Category", self.p_cat, 0, 1),
            ("Store / Vendor", self.p_vendor, 1, 0),
            ("Purchase Date (YYYY-MM-DD) *", self.p_date, 1, 1),
            ("Price Paid", self.p_price, 2, 0),
            ("Currency", self.p_currency, 2, 1),
            ("Warranty (Months)", self.p_warranty, 3, 0),
            ("Return Deadline (YYYY-MM-DD)", self.p_return, 3, 1),
            ("Serial / Model No.", self.p_serial, 4, 0),
            ("Notes", self.p_notes, 4, 1),
        ]
        for label_text, widget, r, c in fields:
            box = QVBoxLayout()
            box.setSpacing(4)
            lbl = QLabel(label_text)
            lbl.setStyleSheet("font-size: 11.5px; font-weight: 700; color: #475569;")
            box.addWidget(lbl)
            box.addWidget(widget)
            grid.addLayout(box, r, c)

        return w

    def _build_subscription_form(self) -> QWidget:
        w = QWidget()
        grid = QGridLayout(w)
        grid.setContentsMargins(0, 6, 0, 0)
        grid.setSpacing(10)

        today_str = date.today().strftime("%Y-%m-%d")

        self.s_name = QLineEdit()
        self.s_name.setPlaceholderText("e.g., Spotify Premium, Netflix")

        self.s_cycle = QComboBox()
        self.s_cycle.addItems(["Monthly", "Quarterly", "Yearly"])

        self.s_amount = QLineEdit()
        self.s_amount.setPlaceholderText("199")

        self.s_currency = QLineEdit("INR")
        self.s_renewal = QLineEdit(today_str)
        self.s_trial = QCheckBox("This is a Free Trial (warn before billing)")
        self.s_trial.setStyleSheet("font-size: 12.5px; font-weight: 600; color: #334155;")
        self.s_notes = QLineEdit()
        self.s_notes.setPlaceholderText("Optional account email or plan details")

        fields = [
            ("Service Name *", self.s_name, 0, 0),
            ("Billing Cycle", self.s_cycle, 0, 1),
            ("Amount *", self.s_amount, 1, 0),
            ("Currency", self.s_currency, 1, 1),
            ("Next Renewal / Trial End *", self.s_renewal, 2, 0),
            ("Notes", self.s_notes, 2, 1),
        ]
        for label_text, widget, r, c in fields:
            box = QVBoxLayout()
            box.setSpacing(4)
            lbl = QLabel(label_text)
            lbl.setStyleSheet("font-size: 11.5px; font-weight: 700; color: #475569;")
            box.addWidget(lbl)
            box.addWidget(widget)
            grid.addLayout(box, r, c)

        grid.addWidget(self.s_trial, 3, 0, 1, 2)
        return w

    def pick_and_scan_receipt(self):
        file_str, _ = QFileDialog.getOpenFileName(
            self,
            "Select Receipt Image or PDF",
            "",
            "Receipts (*.jpg *.jpeg *.png *.webp *.pdf)",
        )
        if not file_str:
            return

        src_path = Path(file_str)
        saved_path = save_uploaded_receipt(src_path.read_bytes(), src_path.name)
        self.receipt_rel_path = str(saved_path.relative_to(BASE_DIR))

        self.scan_status.setText("Scanning receipt with Gemini AI... please wait")
        self.worker = ReceiptScanWorker(saved_path)
        self.worker.finished_scan.connect(self.on_scan_success)
        self.worker.failed_scan.connect(self.on_scan_failed)
        self.worker.start()

    def on_scan_success(self, d: dict):
        self.scan_status.setText("Receipt extracted! Review fields below and click Save.")
        if d.get("item_type") == "subscription":
            self.set_mode("subscription")
            self.s_name.setText(d.get("name", ""))
            self.s_amount.setText(str(d.get("price", 0)))
            self.s_currency.setText(d.get("currency", "INR"))
            self.s_cycle.setCurrentText(d.get("billing_cycle") or "Monthly")
            if d.get("purchase_date"):
                self.s_renewal.setText(d["purchase_date"])
            self.s_trial.setChecked(bool(d.get("is_free_trial")))
        else:
            self.set_mode("product")
            self.p_name.setText(d.get("name", ""))
            self.p_cat.setCurrentText(d.get("category") or "Electronics")
            self.p_vendor.setText(d.get("vendor", ""))
            if d.get("purchase_date"):
                self.p_date.setText(d["purchase_date"])
                try:
                    dt = datetime.strptime(d["purchase_date"], "%Y-%m-%d").date()
                    ret_days = int(d.get("return_window_days") or 7)
                    self.p_return.setText((dt + timedelta(days=ret_days)).strftime("%Y-%m-%d"))
                except ValueError:
                    pass
            self.p_price.setText(str(d.get("price", 0)))
            self.p_currency.setText(d.get("currency", "INR"))
            self.p_warranty.setText(str(d.get("warranty_months", 12)))
            self.p_serial.setText(d.get("serial_number", ""))

    def on_scan_failed(self, err: str, rel_path: str):
        self.receipt_rel_path = rel_path
        self.scan_status.setText(f"Receipt attached, AI skipped: {err}")

    def save_entry(self):
        try:
            if self.current_mode == "product":
                name = self.p_name.text().strip()
                p_date = self.p_date.text().strip()
                if not name or not p_date:
                    QMessageBox.warning(self, "Missing Info", "Product Name and Purchase Date are required.")
                    return
                create_product({
                    "name": name,
                    "category": self.p_cat.currentText(),
                    "vendor": self.p_vendor.text().strip(),
                    "purchase_date": p_date,
                    "price": float(self.p_price.text() or 0),
                    "currency": self.p_currency.text().strip() or "INR",
                    "warranty_months": int(self.p_warranty.text() or 0),
                    "return_deadline": self.p_return.text().strip() or None,
                    "serial_number": self.p_serial.text().strip(),
                    "receipt_path": self.receipt_rel_path,
                    "notes": self.p_notes.text().strip(),
                })
            else:
                s_name = self.s_name.text().strip()
                s_amt = self.s_amount.text().strip()
                s_ren = self.s_renewal.text().strip()
                if not s_name or not s_amt or not s_ren:
                    QMessageBox.warning(self, "Missing Info", "Service Name, Amount, and Renewal Date are required.")
                    return
                create_subscription({
                    "service_name": s_name,
                    "billing_cycle": self.s_cycle.currentText(),
                    "amount": float(s_amt),
                    "currency": self.s_currency.text().strip() or "INR",
                    "next_renewal_date": s_ren,
                    "is_free_trial": self.s_trial.isChecked(),
                    "notes": self.s_notes.text().strip(),
                })
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Save Error", f"Could not save entry:\n{exc}")


class ShelfLifeWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ShelfLife — Warranty, Receipt & Subscription Vault")
        self.resize(1220, 800)
        self.setMinimumSize(980, 640)

        self.active_tab = "products"
        self.search_query = ""
        self.status_filter = "all"

        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addWidget(self._build_sidebar())
        main_layout.addWidget(self._build_workspace(), stretch=1)

        self.refresh_dashboard()

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(250)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 26, 18, 22)
        layout.setSpacing(8)

        # Brand Header
        brand_row = QHBoxLayout()
        logo = QLabel("SL")
        logo.setFixedSize(42, 42)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6366F1, stop:1 #EC4899);"
            "color: white; font-weight: 800; font-size: 16px; border-radius: 12px;"
        )
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t_lbl = QLabel("ShelfLife")
        t_lbl.setObjectName("BrandTitle")
        s_lbl = QLabel("Personal Protection Vault")
        s_lbl.setObjectName("BrandSub")
        title_col.addWidget(t_lbl)
        title_col.addWidget(s_lbl)

        brand_row.addWidget(logo)
        brand_row.addLayout(title_col)
        layout.addLayout(brand_row)
        layout.addSpacing(22)

        sec_lbl = QLabel("VAULT SECTIONS")
        sec_lbl.setObjectName("NavSectionLabel")
        layout.addWidget(sec_lbl)

        self.nav_prod_btn = QPushButton("  Products & Warranties")
        self.nav_prod_btn.setObjectName("NavBtn")
        self.nav_prod_btn.clicked.connect(lambda: self.switch_tab("products"))

        self.nav_sub_btn = QPushButton("  Subscriptions & Trials")
        self.nav_sub_btn.setObjectName("NavBtn")
        self.nav_sub_btn.clicked.connect(lambda: self.switch_tab("subscriptions"))

        layout.addWidget(self.nav_prod_btn)
        layout.addWidget(self.nav_sub_btn)
        layout.addStretch()

        self.api_btn = QPushButton("  Gemini AI Key Setup")
        self.api_btn.setObjectName("SideUtilBtn")
        self.api_btn.clicked.connect(self.open_api_dialog)

        csv_btn = QPushButton("  Export Ledger (.CSV)")
        csv_btn.setObjectName("SideUtilBtn")
        csv_btn.clicked.connect(self.export_csv)

        layout.addWidget(self.api_btn)
        layout.addWidget(csv_btn)
        return sidebar

    def _build_workspace(self) -> QWidget:
        workspace = QWidget()
        layout = QVBoxLayout(workspace)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(18)

        # Top Hero Bar
        hero = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.page_title = QLabel("Products & Warranties")
        self.page_title.setObjectName("PageTitle")
        self.page_sub = QLabel("Track purchase receipts, return deadlines, and active warranty coverage.")
        self.page_sub.setObjectName("PageSub")
        title_box.addWidget(self.page_title)
        title_box.addWidget(self.page_sub)

        add_btn = QPushButton("+ Add Item")
        add_btn.setObjectName("PrimaryBtn")
        add_btn.clicked.connect(self.open_add_dialog)

        hero.addLayout(title_box)
        hero.addStretch()
        hero.addWidget(add_btn)
        layout.addLayout(hero)

        # 7-Day Urgent Alert Banner
        self.alert_banner = QFrame()
        self.alert_banner.setObjectName("AlertBanner")
        alert_layout = QHBoxLayout(self.alert_banner)
        alert_layout.setContentsMargins(16, 12, 16, 12)
        self.alert_label = QLabel("")
        self.alert_label.setWordWrap(True)
        self.alert_label.setStyleSheet("color: #92400E; font-size: 13px; font-weight: 700;")
        alert_layout.addWidget(self.alert_label)
        layout.addWidget(self.alert_banner)

        # Bento Stats Grid
        stats_row = QHBoxLayout()
        stats_row.setSpacing(16)
        self.stat_total_lbl = self._make_stat_card(stats_row, "TRACKED PRODUCTS", "0", "#4F46E5")
        self.stat_val_lbl = self._make_stat_card(stats_row, "PROTECTED VALUE", "INR 0", "#059669")
        self.stat_exp_lbl = self._make_stat_card(stats_row, "EXPIRING IN 30 DAYS", "0", "#D97706")
        self.stat_sub_lbl = self._make_stat_card(stats_row, "MONTHLY SUBSCRIPTIONS", "INR 0", "#7C3AED")
        layout.addLayout(stats_row)

        # Search & Filter Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search item name, store, or serial number...")
        self.search_input.setFixedWidth(340)
        self.search_input.textChanged.connect(self.on_search_changed)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("All Statuses", "all")
        self.filter_combo.addItem("Expiring Soon (<= 30d)", "expiring_soon")
        self.filter_combo.addItem("Active / Safe", "active")
        self.filter_combo.addItem("Expired", "expired")
        self.filter_combo.currentIndexChanged.connect(self.on_filter_changed)

        toolbar.addWidget(self.search_input)
        toolbar.addStretch()
        toolbar.addWidget(self.filter_combo)
        layout.addLayout(toolbar)

        # Scrollable Cards Grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background-color: transparent;")
        self.cards_grid = QGridLayout(self.cards_container)
        self.cards_grid.setContentsMargins(2, 2, 2, 16)
        self.cards_grid.setSpacing(18)
        scroll.setWidget(self.cards_container)
        layout.addWidget(scroll, stretch=1)

        return workspace

    def _make_stat_card(self, parent_layout: QHBoxLayout, title: str, initial: str, accent_hex: str) -> QLabel:
        card = QFrame()
        card.setObjectName("StatCard")
        add_card_shadow(card)

        v = QVBoxLayout(card)
        v.setContentsMargins(18, 14, 18, 16)
        v.setSpacing(6)

        bar = QFrame()
        bar.setFixedHeight(4)
        bar.setStyleSheet(f"background-color: {accent_hex}; border-radius: 2px;")

        lbl = QLabel(title)
        lbl.setObjectName("StatLabel")

        val = QLabel(initial)
        val.setObjectName("StatValue")
        if accent_hex == "#D97706":
            val.setStyleSheet("color: #D97706; font-size: 22px; font-weight: 800;")

        v.addWidget(bar)
        v.addSpacing(4)
        v.addWidget(lbl)
        v.addWidget(val)
        parent_layout.addWidget(card)
        return val

    def switch_tab(self, tab: str):
        self.active_tab = tab
        if tab == "products":
            self.page_title.setText("Products & Warranties")
            self.page_sub.setText("Track purchase receipts, return deadlines, and active warranty coverage.")
        else:
            self.page_title.setText("Subscriptions & Free Trials")
            self.page_sub.setText("Monitor recurring plans and get alerted before free trials auto-bill.")
        self.refresh_dashboard()

    def on_search_changed(self, text: str):
        self.search_query = text.strip().lower()
        self.render_cards()

    def on_filter_changed(self):
        self.status_filter = self.filter_combo.currentData()
        self.render_cards()

    def refresh_dashboard(self):
        self.nav_prod_btn.setProperty("active", self.active_tab == "products")
        self.nav_sub_btn.setProperty("active", self.active_tab == "subscriptions")
        self.nav_prod_btn.style().unpolish(self.nav_prod_btn)
        self.nav_prod_btn.style().polish(self.nav_prod_btn)
        self.nav_sub_btn.style().unpolish(self.nav_sub_btn)
        self.nav_sub_btn.style().polish(self.nav_sub_btn)

        self.products = list_products()
        self.subscriptions = list_subscriptions()
        alerts = get_urgent_alerts(within_days=7)

        self.nav_prod_btn.setText(f"  Products & Warranties   ({len(self.products)})")
        self.nav_sub_btn.setText(f"  Subscriptions & Trials   ({len(self.subscriptions)})")

        key = os.getenv("GEMINI_API_KEY", "").strip()
        has_key = bool(key and key != "your_google_gemini_api_key_here")
        self.api_btn.setText("  Gemini AI Key (Ready)" if has_key else "  Set Gemini AI Key")

        total_val = sum(float(p.get("price") or 0) for p in self.products)
        exp_count = sum(1 for p in self.products if p.get("warranty_status") == "expiring_soon") + sum(
            1 for s in self.subscriptions if s.get("renewal_status") == "expiring_soon"
        )

        monthly_sub = 0.0
        for s in self.subscriptions:
            amt = float(s.get("amount") or 0)
            cyc = s.get("billing_cycle", "Monthly")
            monthly_sub += amt if cyc == "Monthly" else (amt / 3.0 if cyc == "Quarterly" else amt / 12.0)

        self.stat_total_lbl.setText(str(len(self.products)))
        self.stat_val_lbl.setText(f"INR {total_val:,.0f}")
        self.stat_exp_lbl.setText(str(exp_count))
        self.stat_sub_lbl.setText(f"INR {monthly_sub:,.0f}")

        if alerts:
            self.alert_label.setText("Expiring Within 7 Days:   " + "   •   ".join(alerts))
            self.alert_banner.show()
        else:
            self.alert_banner.hide()

        self.render_cards()

    def render_cards(self):
        while self.cards_grid.count():
            item = self.cards_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if self.active_tab == "products":
            items = [
                p for p in self.products
                if (
                    self.search_query in p["name"].lower()
                    or self.search_query in (p.get("vendor") or "").lower()
                    or self.search_query in (p.get("serial_number") or "").lower()
                )
                and (self.status_filter == "all" or p.get("warranty_status") == self.status_filter)
            ]
            if not items:
                self._show_empty_state(
                    "No products in your vault yet",
                    "Click '+ Add Item' to scan a receipt photo/PDF or log a purchase manually.",
                    "product",
                )
                return

            for idx, p in enumerate(items):
                card = self._build_product_card(p)
                self.cards_grid.addWidget(card, idx // 2, idx % 2)
        else:
            subs = [
                s for s in self.subscriptions
                if self.search_query in s["service_name"].lower()
                and (self.status_filter == "all" or s.get("renewal_status") == self.status_filter)
            ]
            if not subs:
                self._show_empty_state(
                    "No subscriptions or free trials tracked",
                    "Click '+ Add Item' and pick 'Subscription / Free Trial' to avoid surprise renewals.",
                    "subscription",
                )
                return

            for idx, s in enumerate(subs):
                card = self._build_subscription_card(s)
                self.cards_grid.addWidget(card, idx // 2, idx % 2)

        self.cards_grid.setRowStretch((len(self.products) + 2) // 2 + 1, 1)

    def _show_empty_state(self, title: str, subtitle: str, mode: str):
        box = QFrame()
        box.setStyleSheet(
            "background-color: #FFFFFF; border: 2px dashed #CBD5E1; border-radius: 18px;"
        )
        v = QVBoxLayout(box)
        v.setContentsMargins(32, 54, 32, 54)
        v.setSpacing(10)
        v.setAlignment(Qt.AlignCenter)

        t = QLabel(title)
        t.setStyleSheet("font-size: 18px; font-weight: 800; border: none;")
        t.setAlignment(Qt.AlignCenter)

        s = QLabel(subtitle)
        s.setStyleSheet("font-size: 13.5px; color: #64748B; border: none;")
        s.setAlignment(Qt.AlignCenter)

        btn = QPushButton("+ Add First Entry")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(lambda: self.open_add_dialog(mode))

        v.addWidget(t)
        v.addWidget(s)
        v.addSpacing(8)
        v.addWidget(btn, alignment=Qt.AlignCenter)
        self.cards_grid.addWidget(box, 0, 0, 1, 2)

    def _status_badge(self, status: str, days_left, suffix: str = "left") -> QLabel:
        if status == "none" or days_left is None:
            text, bg, fg = "No Expiry", "#F1F5F9", "#475569"
        elif days_left < 0:
            text, bg, fg = f"Expired {abs(days_left)}d ago", "#FFF1F2", "#E11D48"
        elif days_left == 0:
            text, bg, fg = "Expires Today", "#FFFBEB", "#D97706"
        elif status == "expiring_soon":
            text, bg, fg = f"{days_left}d {suffix}", "#FFFBEB", "#D97706"
        else:
            text, bg, fg = f"{days_left}d {suffix}", "#ECFDF5", "#059669"

        badge = QLabel(text)
        badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; padding: 4px 11px; "
            "border-radius: 999px; font-size: 11.5px; font-weight: 800;"
        )
        return badge

    def _build_product_card(self, p: dict) -> QFrame:
        card = QFrame()
        card.setObjectName("VaultCard")
        add_card_shadow(card)

        v = QVBoxLayout(card)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(12)

        # Header
        top = QHBoxLayout()
        left = QVBoxLayout()
        left.setSpacing(4)

        cat_pill = QLabel(p.get("category", "Electronics").upper())
        cat_pill.setStyleSheet(
            "background-color: #EEF2FF; color: #4F46E5; font-size: 10.5px; "
            "font-weight: 800; padding: 3px 8px; border-radius: 6px;"
        )
        cat_pill.setFixedWidth(cat_pill.sizeHint().width() + 4)

        title = QLabel(p["name"])
        title.setStyleSheet("font-size: 16.5px; font-weight: 800;")

        vendor = QLabel(f"Store: {p.get('vendor') or 'Direct Purchase'}")
        vendor.setStyleSheet("font-size: 12.5px; color: #64748B;")

        left.addWidget(cat_pill)
        left.addWidget(title)
        left.addWidget(vendor)

        badge = self._status_badge(p.get("warranty_status", "none"), p.get("warranty_days_left"))
        top.addLayout(left)
        top.addStretch()
        top.addWidget(badge, alignment=Qt.AlignTop)
        v.addLayout(top)

        # Specs Grid
        specs = QFrame()
        specs.setObjectName("SpecBox")
        sg = QGridLayout(specs)
        sg.setContentsMargins(12, 10, 12, 10)
        sg.setSpacing(8)

        r_days = p.get("return_days_left")
        ret_str = f"{r_days}d left ({p.get('return_deadline')})" if (r_days is not None and r_days >= 0) else f"Ended ({p.get('return_deadline') or '-'})"

        pairs = [
            ("PRICE PAID", f"{p.get('currency', 'INR')} {float(p.get('price') or 0):,.2f}", 0, 0),
            ("PURCHASED ON", p.get("purchase_date", "-"), 0, 1),
            ("WARRANTY UNTIL", p.get("warranty_expiry") or "No Warranty", 1, 0),
            ("RETURN WINDOW", ret_str, 1, 1),
        ]
        for k, val, r, c in pairs:
            cell = QVBoxLayout()
            cell.setSpacing(1)
            kl = QLabel(k)
            kl.setStyleSheet("font-size: 10px; font-weight: 700; color: #94A3B8; border: none;")
            vl = QLabel(val)
            vl.setStyleSheet("font-size: 12.5px; font-weight: 700; color: #1E293B; border: none;")
            cell.addWidget(kl)
            cell.addWidget(vl)
            sg.addLayout(cell, r, c)

        v.addWidget(specs)

        # Action Footer
        actions = QHBoxLayout()
        actions.setSpacing(8)

        if p.get("receipt_path"):
            rec_btn = QPushButton("View Receipt")
            rec_btn.setObjectName("SecondaryBtn")
            rec_btn.clicked.connect(lambda _, pid=p["id"]: self.open_receipt(pid))
            actions.addWidget(rec_btn)

        claim_btn = QPushButton("Claim PDF")
        claim_btn.setObjectName("CardActionPrimary")
        claim_btn.clicked.connect(lambda _, pid=p["id"]: self.make_claim_pdf(pid))
        actions.addWidget(claim_btn)

        actions.addStretch()

        del_btn = QPushButton("Delete")
        del_btn.setObjectName("DangerBtn")
        del_btn.clicked.connect(lambda _, pid=p["id"]: self.remove_product(pid))
        actions.addWidget(del_btn)

        v.addLayout(actions)
        return card

    def _build_subscription_card(self, s: dict) -> QFrame:
        card = QFrame()
        card.setObjectName("VaultCard")
        add_card_shadow(card)

        v = QVBoxLayout(card)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(12)

        top = QHBoxLayout()
        left = QVBoxLayout()
        left.setSpacing(4)

        tag_text = "FREE TRIAL" if s.get("is_free_trial") else f"{s.get('billing_cycle', 'Monthly').upper()} PLAN"
        tag_bg = "#F5F3FF" if s.get("is_free_trial") else "#EEF2FF"
        tag_fg = "#7C3AED" if s.get("is_free_trial") else "#4F46E5"
        tag = QLabel(tag_text)
        tag.setStyleSheet(
            f"background-color: {tag_bg}; color: {tag_fg}; font-size: 10.5px; "
            "font-weight: 800; padding: 3px 8px; border-radius: 6px;"
        )
        tag.setFixedWidth(tag.sizeHint().width() + 4)

        title = QLabel(s["service_name"])
        title.setStyleSheet("font-size: 16.5px; font-weight: 800;")

        left.addWidget(tag)
        left.addWidget(title)

        suffix = "trial left" if s.get("is_free_trial") else "to renewal"
        badge = self._status_badge(s.get("renewal_status", "none"), s.get("days_left"), suffix)

        top.addLayout(left)
        top.addStretch()
        top.addWidget(badge, alignment=Qt.AlignTop)
        v.addLayout(top)

        specs = QFrame()
        specs.setObjectName("SpecBox")
        sg = QGridLayout(specs)
        sg.setContentsMargins(12, 10, 12, 10)
        sg.setSpacing(8)

        pairs = [
            ("AMOUNT", f"{s.get('currency', 'INR')} {float(s.get('amount') or 0):,.2f}", 0, 0),
            ("NEXT RENEWAL", s.get("next_renewal_date", "-"), 0, 1),
        ]
        for k, val, r, c in pairs:
            cell = QVBoxLayout()
            cell.setSpacing(1)
            kl = QLabel(k)
            kl.setStyleSheet("font-size: 10px; font-weight: 700; color: #94A3B8; border: none;")
            vl = QLabel(val)
            vl.setStyleSheet("font-size: 12.5px; font-weight: 700; color: #1E293B; border: none;")
            cell.addWidget(kl)
            cell.addWidget(vl)
            sg.addLayout(cell, r, c)

        v.addWidget(specs)

        actions = QHBoxLayout()
        renew_btn = QPushButton("Mark Renewed")
        renew_btn.setObjectName("CardActionPrimary")
        renew_btn.clicked.connect(lambda _, sid=s["id"]: self.renew_sub(sid))

        del_btn = QPushButton("Delete")
        del_btn.setObjectName("DangerBtn")
        del_btn.clicked.connect(lambda _, sid=s["id"]: self.remove_sub(sid))

        actions.addWidget(renew_btn)
        actions.addStretch()
        actions.addWidget(del_btn)
        v.addLayout(actions)
        return card

    def open_add_dialog(self, mode: str = None):
        default_mode = mode or ("subscription" if self.active_tab == "subscriptions" else "product")
        dlg = AddItemDialog(default_mode=default_mode, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self.refresh_dashboard()

    def open_api_dialog(self):
        dlg = ApiKeyDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            self.refresh_dashboard()

    def open_receipt(self, product_id: int):
        p = get_product(product_id)
        if p and p.get("receipt_path"):
            full_path = BASE_DIR / p["receipt_path"]
            if full_path.exists():
                open_in_windows(full_path)

    def make_claim_pdf(self, product_id: int):
        p = get_product(product_id)
        if p:
            pdf_path = generate_warranty_claim_pdf(p)
            open_in_windows(pdf_path)

    def remove_product(self, product_id: int):
        reply = QMessageBox.question(self, "Delete Product", "Delete this product record?")
        if reply == QMessageBox.Yes:
            delete_product(product_id)
            self.refresh_dashboard()

    def renew_sub(self, sub_id: int):
        renew_subscription(sub_id)
        self.refresh_dashboard()

    def remove_sub(self, sub_id: int):
        reply = QMessageBox.question(self, "Delete Subscription", "Delete this subscription?")
        if reply == QMessageBox.Yes:
            delete_subscription(sub_id)
            self.refresh_dashboard()

    def export_csv(self):
        csv_path = export_all_to_csv(list_products(), list_subscriptions())
        open_in_windows(csv_path.parent)


def main() -> None:
    init_db()
    send_startup_toast()

    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)

    window = ShelfLifeWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()