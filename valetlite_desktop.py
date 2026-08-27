import os, sys, time, threading, socket, json;
from functools import partial
import sqlite3, hashlib, secrets
import requests
from PySide6.QtWidgets import QHeaderView
from PySide6.QtCore import Qt, QDate, QSize
from PySide6.QtWidgets import (
    QApplication, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QFileDialog, QTableWidget, QTableWidgetItem, QMessageBox,
    QTextEdit, QDialog, QFormLayout, QCheckBox, QInputDialog, QGridLayout, QGroupBox,
    QToolButton
)
from PySide6.QtGui import QPixmap, QPalette, QColor, QIcon
import qrcode

# =========================
# Konfigurasi koneksi backend
# =========================
API_HOST = "127.0.0.1"
API_PORT = int(os.getenv("PORT", "8080"))
BASE = f"http://{API_HOST}:{API_PORT}"                # endpoint lokal
API_BASE = os.environ.get("VALETLITE_API_BASE", "http://127.0.0.1:8080")  # auth backend
DB_PATH = os.path.abspath("./valetlite.db")
PARKING_SLOTS = [f"{row}{num}" for row in ("A", "B") for num in range(1, 11)]

# =========================
# THEME (Palette + QSS) — DISATUKAN DI FILE INI
# =========================
STYLE_QSS = """
/* ===== Global & ScrollBar ===== */
QWidget {
  font-family: Inter, "Segoe UI", Arial, sans-serif;
  font-size: 14px;
  color: #e2e8f0;
}
QDialog, QWidget { background-color: #0b0f19; }
QLabel#hint { color: #64748b; font-size: 13px; }

QScrollBar:vertical {
    border: none;
    background: #0f172a;
    width: 10px;
    margin: 0px 0px 0px 0px;
}
QScrollBar::handle:vertical {
    background: #334155;
    min-height: 20px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #475569;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: #0f172a;
    height: 10px;
    margin: 0px 0px 0px 0px;
}
QScrollBar::handle:horizontal {
    background: #334155;
    min-width: 20px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover {
    background: #475569;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ===== Inputs ===== */
QLineEdit, QTextEdit, QComboBox, QPlainTextEdit {
  background: #111827;
  border: 1px solid #1f2937;
  border-radius: 8px;
  padding: 10px 14px;
  color: #f8fafc;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
  border: 1px solid #3b82f6;
  background: #0b0f19;
}
QComboBox::drop-down { border: none; }

/* ===== Tabel ===== */
QTableWidget {
  background: #111827;
  border: 1px solid #1f2937;
  border-radius: 12px;
  gridline-color: transparent;
  outline: none;
}
QTableWidget::item {
  padding: 8px;
  border-bottom: 1px solid #1f2937;
}
QTableWidget::item:selected {
  background: #1e3a8a;
  color: #ffffff;
}
QHeaderView::section {
  background: #0f172a;
  color: #94a3b8;
  padding: 12px;
  border: none;
  border-bottom: 2px solid #1f2937;
  font-weight: 700;
  text-transform: uppercase;
  font-size: 12px;
}
QHeaderView { background: transparent; }

/* ===== Tombol Default & Khusus ===== */
QPushButton {
  background: #2563eb;
  border: none;
  color: white;
  padding: 10px 20px;
  border-radius: 8px;
  font-weight: 600;
}
QPushButton:hover {
  background: #3b82f6;
}
QPushButton:pressed {
  background: #1d4ed8;
}
QPushButton:disabled { background: #1f2937; color: #475569; }

QPushButton#btnCash {
  background: #059669;
  border-radius: 16px; /* Pill shape */
  padding: 6px 14px;
  font-size: 12px;
}
QPushButton#btnCash:hover { background: #10b981; }

QPushButton#btnNonCash {
  background: #4f46e5;
  border-radius: 16px; /* Pill shape */
  padding: 6px 14px;
  font-size: 12px;
}
QPushButton#btnNonCash:hover { background: #6366f1; }

QPushButton#pill {
  background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #10b981, stop:1 #3b82f6);
  border:none;
  color:white;
  padding:6px 14px;
  border-radius:16px;
  font-weight:600;
  font-size:13px;
}

QToolButton#slotEmpty {
  background: #0b0f19;
  border: 2px dashed #10b981;
  color: #34d399;
  border-radius: 8px;
  font-weight: 700;
}
QToolButton#slotEmpty:hover {
  background: #064e3b;
  border: 2px solid #34d399;
}

QToolButton#slotSelected {
  background: #0369a1;
  border: 2px solid #38bdf8;
  color: #e0f2fe;
  border-radius: 8px;
  font-weight: 800;
}

QToolButton#slotOccupied {
  background: #7f1d1d;
  border: 2px solid #ef4444;
  color: #fecaca;
  border-radius: 8px;
  font-weight: 800;
}
QToolButton#slotOccupied:hover {
  background: #991b1b;
}

QToolButton#slotUnknown {
  background: #111827;
  border: 1px dashed #374151;
  color: #6b7280;
  border-radius: 8px;
}

/* ===== Card ===== */
QGroupBox#card, QWidget#card {
  border: 1px solid #1f2937;
  border-radius: 16px;
  padding: 20px;
  background: #111827;
}
QGroupBox::title {
  subcontrol-origin: margin;
  left: 14px;
  padding: 0 8px;
  color: #e2e8f0;
  font-weight: 700;
}

/* ===== MessageBox ===== */
QMessageBox { background: #0b0f19; }

/* ===== QTabWidget ===== */
QTabWidget::pane {
  border: 1px solid #1f2937;
  border-radius: 12px;
  background: #0b0f19;
  top: -1px;
}
QTabBar::tab {
  background: transparent;
  border: none;
  border-bottom: 3px solid transparent;
  padding: 12px 24px;
  color: #64748b;
  font-weight: 600;
}
QTabBar::tab:selected {
  color: #3b82f6;
  border-bottom: 3px solid #3b82f6;
}
QTabBar::tab:hover:!selected {
  color: #e2e8f0;
}
"""

def apply_theme(app):
    """ Terapkan Fusion dark palette + stylesheet QSS di atas. """
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(11, 15, 25))        # #0b0f19
    pal.setColor(QPalette.ColorRole.WindowText, QColor(226, 232, 240)) # #e2e8f0
    pal.setColor(QPalette.ColorRole.Base, QColor(17, 24, 39))          # #111827
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(15, 23, 42)) # #0f172a
    pal.setColor(QPalette.ColorRole.Text, QColor(226, 232, 240))
    pal.setColor(QPalette.ColorRole.Button, QColor(17, 24, 39))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(226, 232, 240))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(59, 130, 246))   # #3b82f6
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    app.setPalette(pal)
    app.setStyleSheet(STYLE_QSS)

# =========================
# Util server lokal (start uvicorn)
# =========================
def start_api_server_once():
    def is_open():
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.2)
            try:
                s.connect((API_HOST, API_PORT))
                return True
            except:
                return False
    if is_open():
        return
    def run():
        os.system(f"{sys.executable} -m uvicorn backend.app:app --host 0.0.0.0 --port {API_PORT}")
    th = threading.Thread(target=run, daemon=True)
    th.start()
    for _ in range(60):
        if is_open():
            return
        time.sleep(0.2)

def http(method, path, **kw):
    url = BASE + path
    r = requests.request(method, url, timeout=30, **kw)
    if r.status_code >= 400:
        try:
            detail = r.json()
        except Exception:
            detail = r.text
        raise RuntimeError(f"{r.status_code}: {detail}")
    return r

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = API_HOST
    finally:
        s.close()
    return ip

# =========================
# DB lokal (untuk login offline)
# =========================
def ensure_user_table():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS local_user (
        username TEXT PRIMARY KEY,
        full_name TEXT,
        salt TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at_utc INTEGER NOT NULL
    );
    """)
    con.commit()
    con.close()

def _hash(pw: str, salt: str) -> str:
    return hashlib.sha256((salt + pw).encode("utf-8")).hexdigest()

def _upsert_local_user(username: str, full_name: str, password: str):
    salt = secrets.token_hex(16)
    h = _hash(password, salt)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS local_user(
            username TEXT PRIMARY KEY,
            full_name TEXT,
            salt TEXT,
            password_hash TEXT,
            created_at_utc INTEGER
        )
    """)
    cur.execute("SELECT username FROM local_user WHERE username=?", (username,))
    exists = cur.fetchone() is not None
    if exists:
        cur.execute("UPDATE local_user SET full_name=?, salt=?, password_hash=? WHERE username=?",
                    (full_name.strip(), salt, h, username))
    else:
        cur.execute(
            "INSERT INTO local_user(username, full_name, salt, password_hash, created_at_utc) "
            "VALUES(?,?,?,?,strftime('%s','now'))",
            (username, full_name.strip(), salt, h)
        )
    con.commit()
    con.close()

def verify_local_user(username: str, password: str) -> bool:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT salt, password_hash FROM local_user WHERE username=?", (username.strip(),))
    row = cur.fetchone()
    con.close()
    if not row:
        return False
    salt, stored = row
    return _hash(password, salt) == stored

# =========================
# API backend (auth)
# =========================
def backend_register(username: str, password: str, full_name: str, role: str = "OPERATOR"):
    try:
        r = requests.post(
            f"{API_BASE}/api/auth/register",
            json={"username": username, "password": password, "full_name": full_name, "role": role},
            timeout=10
        )
        if r.status_code == 200:
            return True, None
        try:
            detail = r.json().get("detail", None)
        except Exception:
            detail = None
        if r.status_code == 400 and detail == "username_exists":
            return True, None
        return False, f"Gagal daftar ke server: {detail or r.text}"
    except Exception as e:
        return False, f"Server tidak dapat dihubungi: {e}"

def backend_login(username: str, password: str, remember: bool = False):
    try:
        r = requests.post(
            f"{API_BASE}/api/auth/login",
            json={"username": username, "password": password, "remember": remember},
            timeout=10
        )
        if r.status_code == 200:
            return True, None
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        return False, f"Login server gagal: {detail}"
    except Exception as e:
        return False, f"Server tidak dapat dihubungi: {e}"

# =========================
# Dialogs
# =========================
class RegisterDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Register Akun")
        lay = QFormLayout(self)
        self.e_full = QLineEdit(); self.e_user = QLineEdit(); self.e_pass = QLineEdit(); self.e_pass2 = QLineEdit()
        self.e_pass.setEchoMode(QLineEdit.Password); self.e_pass2.setEchoMode(QLineEdit.Password)
        lay.addRow("Nama lengkap", self.e_full)
        lay.addRow("Username", self.e_user)
        lay.addRow("Password", self.e_pass)
        lay.addRow("Ulangi password", self.e_pass2)
        bt = QHBoxLayout(); b_ok = QPushButton("Daftar"); b_cancel = QPushButton("Batal")
        b_ok.clicked.connect(self.try_register); b_cancel.clicked.connect(self.reject)
        bt.addWidget(b_ok); bt.addWidget(b_cancel); lay.addRow(bt)

    def try_register(self):
        f, u, p1, p2 = self.e_full.text().strip(), self.e_user.text().strip(), self.e_pass.text(), self.e_pass2.text()
        if not u or not p1:
            QMessageBox.warning(self, "Oops", "Username & password wajib.")
            return
        if p1 != p2:
            QMessageBox.warning(self, "Oops", "Password tidak sama.")
            return

        ok_server, err_server = backend_register(u, p1, f, "OPERATOR")
        if not ok_server and ("username_exists" not in (err_server or "")):
            QMessageBox.warning(self, "Peringatan", f"{err_server}\nAkun lokal tetap dibuat untuk offline.")

        _upsert_local_user(u, f, p1)
        QMessageBox.information(self, "Sukses", "Akun dibuat & disinkronkan.\nSilakan login.")
        self.accept()

class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Login Operator")
        self.setModal(True)
        lay = QFormLayout(self)
        self.e_user = QLineEdit(); self.e_pass = QLineEdit(); self.e_pass.setEchoMode(QLineEdit.Password)
        self.cb_show = QCheckBox("Tampilkan password")
        self.cb_show.toggled.connect(lambda v: self.e_pass.setEchoMode(QLineEdit.Normal if v else QLineEdit.Password))
        lay.addRow("Username", self.e_user)
        lay.addRow("Password", self.e_pass)
        lay.addRow(self.cb_show)
        row = QHBoxLayout(); b_login = QPushButton("Login"); b_reg = QPushButton("Register"); b_cancel = QPushButton("Keluar")
        b_login.clicked.connect(self.try_login); b_reg.clicked.connect(self.open_register); b_cancel.clicked.connect(self.reject)
        row.addWidget(b_login); row.addWidget(b_reg); row.addWidget(b_cancel)
        lay.addRow(row)
        self.logged_user = None

    def try_login(self):
        u, p = self.e_user.text().strip(), self.e_pass.text()
        if not u or not p:
            QMessageBox.warning(self, "Oops", "Isi username & password.")
            return

        if verify_local_user(u, p):
            self.logged_user = u
            self.accept()
            return

        ok_server, err_server = backend_login(u, p, remember=False)
        if ok_server:
            _upsert_local_user(u, u, p)  # sinkronisasi lokal
            self.logged_user = u
            self.accept()
            return

        QMessageBox.critical(self, "Gagal", err_server or "Username atau password salah.")

    def open_register(self):
        dlg = RegisterDialog(self)
        dlg.exec()

# =========================
# Popup Kode Capture
# =========================
class CodePopup(QDialog):
    def __init__(self, plate, code, expires_utc, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Kode Capture")
        self.setModal(True)
        self.setMinimumWidth(360)
        lay = QVBoxLayout(self)

        lab1 = QLabel(f"Plat: <b>{plate}</b>"); lab1.setAlignment(Qt.AlignCenter)
        lab2 = QLabel(code); lab2.setAlignment(Qt.AlignCenter)
        lab2.setStyleSheet("font-size:56px;font-weight:800;letter-spacing:6px;")
        exp_local = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(expires_utc))
        lab3 = QLabel(f"Kedaluwarsa: {exp_local}"); lab3.setAlignment(Qt.AlignCenter)

        row = QHBoxLayout()
        btn_copy = QPushButton("Copy Kode"); btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(code))
        btn_ok = QPushButton("Tutup"); btn_ok.clicked.connect(self.accept)
        row.addWidget(btn_copy); row.addWidget(btn_ok)

        lay.addWidget(lab1); lay.addWidget(lab2); lay.addWidget(lab3); lay.addLayout(row)

# =========================
# Aplikasi Utama
# =========================
class DesktopApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ValetLite+ — Operator Desktop")
        self.resize(1000, 680)
        start_api_server_once()
        self.parking_buttons = {}
        self.parking_state = {}
        self.selected_slot = None

        tabs = QTabWidget()
        tabs.addTab(self.page_checkin(), "Check-in")
        tabs.addTab(self.page_upload_pc(), "Upload (PC)")
        tabs.addTab(self.page_tickets(), "Daftar Tiket")
        tabs.addTab(self.page_report(), "Laporan Harian")

        lay = QVBoxLayout(self)
        lay.addWidget(tabs)

    # ---------- Check-in ----------
    def page_checkin(self):
        w = QWidget(); v = QVBoxLayout(w)

        row1 = QHBoxLayout()
        self.in_plate = QLineEdit(); self.in_plate.setPlaceholderText("DD 1234 OKE")
        self.in_type = QComboBox(); self.in_type.addItems(["MOBIL", "MOTOR"])
        row1.addWidget(QLabel("Plat:")); row1.addWidget(self.in_plate, 2)
        row1.addWidget(QLabel("Tipe:")); row1.addWidget(self.in_type, 1)

        row2 = QHBoxLayout()
        btn = QPushButton("Buat Tiket"); btn.clicked.connect(self.create_ticket)
        btn_mobile = QPushButton("Tampilkan URL Mobile"); btn_mobile.clicked.connect(self.open_mobile_url)
        row2.addWidget(btn); row2.addWidget(btn_mobile)

        self.out_checkin = QLabel("Siap.")
        self.out_checkin.setObjectName("hint")

        self.parking_map = self.build_parking_map()

        v.addLayout(row1); v.addLayout(row2); v.addWidget(self.out_checkin)
        v.addWidget(self.parking_map)
        self.refresh_parking_slots()
        return w

    def create_ticket(self):
        plate = self.in_plate.text().strip()
        vtype = self.in_type.currentText()
        if not plate:
            QMessageBox.warning(self, "Oops", "Isi plat kendaraan.")
            return
        if not self.selected_slot:
            QMessageBox.warning(self, "Oops", "Pilih slot parkir hijau dulu.")
            return
        try:
            slot = requests.utils.quote(self.selected_slot)
            r = http("POST", f"/api/tickets?plate={requests.utils.quote(plate)}&vehicle_type={vtype}&parking_slot={slot}")
            data = r.json()
        except Exception as e:
            QMessageBox.critical(self, "Gagal", str(e)); return

        self.out_checkin.setText(
            f"Tiket: {data['ticket_id']} | Slot: {data.get('parking_slot') or '-'} | Kode: {data['capture_code']}"
        )
        self.in_plate.clear()
        self.selected_slot = None
        self.refresh_parking_slots()
        if hasattr(self, "tbl"):
            self.load_tickets()
        CodePopup(plate, data["capture_code"], data["expires_at_utc"], self).exec()

    def build_parking_map(self):
        box = QGroupBox("Visual Mapping Slot Parkir")
        box.setObjectName("card")
        lay = QVBoxLayout(box)

        legend = QLabel("Hijau = kosong, merah = terisi. Isi plat lalu klik slot hijau untuk check-in; klik slot merah untuk proses keluar.")
        legend.setObjectName("hint")

        grid = QGridLayout()
        grid.setSpacing(10)

        # Row 0: A1-A10
        for i in range(1, 11):
            slot = f"A{i}"
            btn = QToolButton()
            btn.setText(slot)
            btn.setObjectName("slotUnknown")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(48, 48))
            btn.setFixedSize(70, 90)
            btn.clicked.connect(partial(self.handle_slot_click, slot))
            self.parking_buttons[slot] = btn
            grid.addWidget(btn, 0, i-1)

        # Row 1: Road (Spacers or a label)
        road = QLabel("JALUR KENDARAAN")
        road.setAlignment(Qt.AlignmentFlag.AlignCenter)
        road.setStyleSheet("color: #475569; font-weight: 800; font-size: 16px; letter-spacing: 4px; padding: 10px 0;")
        grid.addWidget(road, 1, 0, 1, 10)

        # Row 2: B1-B10
        for i in range(1, 11):
            slot = f"B{i}"
            btn = QToolButton()
            btn.setText(slot)
            btn.setObjectName("slotUnknown")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(48, 48))
            btn.setFixedSize(70, 90)
            btn.clicked.connect(partial(self.handle_slot_click, slot))
            self.parking_buttons[slot] = btn
            grid.addWidget(btn, 2, i-1)

        refresh = QPushButton("Refresh Mapping")
        refresh.clicked.connect(self.refresh_parking_slots)

        top_lay = QHBoxLayout()
        top_lay.addWidget(legend)
        top_lay.addStretch()
        top_lay.addWidget(refresh)

        lay.addLayout(top_lay)
        lay.addLayout(grid)
        return box

    def handle_slot_click(self, slot):
        item = self.parking_state.get(slot, {})
        if item.get("occupied"):
            method, ok = QInputDialog.getItem(
                self,
                "Metode Pembayaran",
                f"Slot {slot} terisi oleh {item.get('plate') or '-'}.\nPilih metode pembayaran:",
                ["CASH", "NONCASH"],
                0,
                False
            )
            if ok:
                self.checkout(item["ticket_id"], method)
            return

        self.selected_slot = slot
        self.refresh_parking_slots()
        if self.in_plate.text().strip():
            self.create_ticket()
        else:
            self.out_checkin.setText(f"Slot {slot} dipilih. Isi plat kendaraan lalu klik Buat Tiket.")

    def refresh_parking_slots(self):
        try:
            rows = http("GET", "/api/parking-slots").json()
        except Exception as e:
            self.out_checkin.setText(f"Gagal memuat mapping slot: {e}")
            return

        self.parking_state = {r["slot"]: r for r in rows}

        car_icon = QIcon(os.path.join("ui", "car.svg"))
        empty_icon = QIcon()

        for slot in PARKING_SLOTS:
            btn = self.parking_buttons.get(slot)
            if not btn:
                continue
            item = self.parking_state.get(slot, {})
            if item.get("occupied"):
                btn.setText(f"{slot}\n{item.get('plate') or '-'}")
                btn.setIcon(car_icon)
                btn.setObjectName("slotOccupied")
            elif slot == self.selected_slot:
                btn.setText(f"{slot}\nDipilih")
                btn.setIcon(empty_icon)
                btn.setObjectName("slotSelected")
            else:
                btn.setText(slot)
                btn.setIcon(empty_icon)
                btn.setObjectName("slotEmpty")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def open_mobile_url(self):
        url = f"http://{local_ip()}:{API_PORT}/pwa/"
        img = qrcode.make(url)
        tmp_path = os.path.join(os.getcwd(), "pwa_qr.png")
        img.save(tmp_path)

        dlg = QDialog(self)
        dlg.setWindowTitle("Scan QR untuk buka ValetLite+ Mobile")
        lay = QVBoxLayout(dlg)
        lab = QLabel(dlg)
        pix = QPixmap(tmp_path)
        lab.setPixmap(pix)
        lay.addWidget(lab)
        lay.addWidget(QLabel(url))
        dlg.exec()

    # ---------- Upload PC ----------
    def page_upload_pc(self):
        w = QWidget(); v = QVBoxLayout(w)
        row1 = QHBoxLayout()
        self.up_code = QLineEdit()
        self.up_code.setPlaceholderText("Masukkan KODE CAPTURE (cth: 7FQ9B2LK)")
        self.up_file = QLineEdit(); self.up_file.setPlaceholderText("Pilih file .mp4 (≤200MB)")
        btn_browse = QPushButton("Browse"); btn_browse.clicked.connect(self.browse_video)
        row1.addWidget(QLabel("Kode:")); row1.addWidget(self.up_code, 1)
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("File:")); row2.addWidget(self.up_file, 1); row2.addWidget(btn_browse)

        btn = QPushButton("Upload"); btn.clicked.connect(self.do_upload)
        self.up_info = QLabel("")

        v.addLayout(row1); v.addLayout(row2); v.addWidget(btn); v.addWidget(self.up_info)
        return w

    def browse_video(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pilih Video", "", "Video MP4 (*.mp4)")
        if path:
            self.up_file.setText(path)

    def do_upload(self):
        code = self.up_code.text().strip().upper().replace(" ", "")
        path = self.up_file.text().strip()
        if not code or not path:
            QMessageBox.warning(self, "Oops", "Isi kode & pilih file."); return
        try:
            with open(path, "rb") as f:
                r = http("POST", f"/api/upload?code={requests.utils.quote(code)}",
                         files={"file": ("video.mp4", f, "video/mp4")})
            data = r.json()
            self.up_info.setText(f"Upload OK → tiket {data['ticket_id']}")
        except Exception as e:
            QMessageBox.critical(self, "Gagal", str(e))

    # ---------- Tickets ----------
    def page_tickets(self):
        w = QWidget(); v = QVBoxLayout(w)
        v.setContentsMargins(20, 20, 20, 20)
        v.setSpacing(16)
        
        rowf = QHBoxLayout()
        self.f_status = QComboBox(); self.f_status.addItems(["(semua)", "PENDING_VIDEO", "PARKED", "RELEASED"])
        self.f_plate = QLineEdit(); self.f_plate.setPlaceholderText("cari plat…")
        btn_show = QPushButton("Tampilkan"); btn_show.clicked.connect(self.load_tickets)
        rowf.addWidget(QLabel("Status:")); rowf.addWidget(self.f_status)
        rowf.addWidget(QLabel("Plat:")); rowf.addWidget(self.f_plate)
        rowf.addWidget(btn_show)
        rowf.addStretch()

        self.tbl = QTableWidget(0, 7)
        self.tbl.setHorizontalHeaderLabels(["Masuk (local)", "Plat", "Tipe", "Slot", "Status", "Video", "Aksi"])
        self.tbl.horizontalHeader().setStretchLastSection(True)
        self.tbl.verticalHeader().setDefaultSectionSize(50)
        self.tbl.setAlternatingRowColors(True)
        self.tbl.setShowGrid(False)
        self.tbl.setColumnWidth(6, 260)
        self.tbl.verticalHeader().setVisible(False)

        v.addLayout(rowf); v.addWidget(self.tbl)
        return w

    def load_tickets(self):
        q = []
        st = self.f_status.currentText()
        if st != "(semua)":
            q.append(("status", st))
        pl = self.f_plate.text().strip()
        if pl:
            q.append(("plate", pl))
        qs = "&".join([f"{k}={requests.utils.quote(v)}" for k, v in q])
        path = "/api/tickets" + (f"?{qs}" if qs else "")
        try:
            rows = http("GET", path).json()
        except Exception as e:
            QMessageBox.critical(self, "Gagal", str(e)); return

        self.tbl.setRowCount(0)
        for r in rows:
            row = self.tbl.rowCount(); self.tbl.insertRow(row)
            t_local = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["checkin_at_utc"]))
            vals = [t_local, r["plate"], r["vehicle_type"], r.get("parking_slot") or "-", r["status"], r["video_status"]]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self.tbl.setItem(row, c, item)

            cell = QWidget(); h = QHBoxLayout(cell)
            h.setContentsMargins(8, 6, 8, 6)
            h.setSpacing(8)
            
            b1 = QPushButton("💵 CASH")
            b1.setObjectName("btnCash")
            b1.setCursor(Qt.CursorShape.PointingHandCursor)
            b1.clicked.connect(partial(self.checkout, r["id"], "CASH"))
            
            b2 = QPushButton("💳 NON-CASH")
            b2.setObjectName("btnNonCash")
            b2.setCursor(Qt.CursorShape.PointingHandCursor)
            b2.clicked.connect(partial(self.checkout, r["id"], "NONCASH"))
            
            if r["status"] not in ("PARKED", "PENDING_VIDEO"):
                b1.setEnabled(False); b2.setEnabled(False)
                
            h.addWidget(b1); h.addWidget(b2); h.addStretch()
            self.tbl.setCellWidget(row, 6, cell)

    def checkout(self, ticket_id, method):
        code, ok = QInputDialog.getText(
            self,
            "Konfirmasi Kepemilikan",
            "Masukkan Kode Capture (cth: 7FQ9B2LK):"
        )
        if not ok or not code.strip():
            return
        confirm_code = code.strip().upper().replace(" ", "")
        try:
            data = http(
                "POST",
                f"/api/checkout/{ticket_id}?method={method}&confirm_code={confirm_code}"
            ).json()
        except Exception as e:
            QMessageBox.critical(self, "Gagal", str(e)); return

        QMessageBox.information(self, "Sukses",
                                f"Total: Rp {data['amount']:,} ({data['method']})")
        self.load_tickets()
        if hasattr(self, "parking_buttons"):
            self.refresh_parking_slots()

    # ---------- Laporan ----------
    def page_report(self):
        w = QWidget(); v = QVBoxLayout(w)

        row = QHBoxLayout()
        self.d_date = QDate.currentDate()
        self.in_date = QLineEdit(self.d_date.toString("yyyy-MM-dd"))
        btn = QPushButton("Ambil Laporan"); btn.clicked.connect(self.load_report)
        btn_pdf = QPushButton("Export PDF"); btn_pdf.clicked.connect(self.export_pdf)
        btn_docx = QPushButton("Export Word"); btn_docx.clicked.connect(self.export_docx)
        row.addWidget(QLabel("Tanggal (YYYY-MM-DD):")); row.addWidget(self.in_date)
        row.addWidget(btn); row.addWidget(btn_pdf); row.addWidget(btn_docx)

        self.txt = QTextEdit(); self.txt.setReadOnly(True)

        v.addLayout(row); v.addWidget(self.txt)
        return w

    def load_report(self):
        date = self.in_date.text().strip()
        try:
            data = http("GET", f"/api/reports/daily?date={date}").json()
            self.last_report = data
            # tampilkan ringkasan rapi
            s = data["summary"]
            lines = [
                f"Laporan {data['date']}",
                f"Total transaksi: {s['count']}",
                f"Total pendapatan: Rp {s['sum']:,}",
                f"MOBIL: {s['by_vehicle']['MOBIL']['count']} transaksi (Rp {s['by_vehicle']['MOBIL']['sum']:,})",
                f"MOTOR: {s['by_vehicle']['MOTOR']['count']} transaksi (Rp {s['by_vehicle']['MOTOR']['sum']:,})",
                "",
                "Daftar pembayaran:",
            ]
            for p in data["payments"]:
                t_local = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p["paid_at_utc"]))
                lines.append(f"- {t_local} | {p['plate']} ({p['vehicle_type']}) | Rp {p['amount']:,} | {p['method']}")
            self.txt.setPlainText("\n".join(lines))
        except Exception as e:
            QMessageBox.critical(self, "Gagal", str(e))

    # ---------- Export Helpers ----------
    def _ensure_report(self):
        if not hasattr(self, "last_report"):
            QMessageBox.information(self, "Info", "Ambil laporan dulu.")
            return None
        return self.last_report

    def export_pdf(self):
        data = self._ensure_report()
        if not data: return
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.units import mm
            from reportlab.pdfgen import canvas
            from reportlab.platypus import Table, TableStyle
        except Exception:
            QMessageBox.warning(self, "Info", "Package 'reportlab' belum terpasang.\nJalankan: pip install reportlab")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Simpan PDF", f"laporan_{data['date']}.pdf", "PDF (*.pdf)")
        if not path: return

        c = canvas.Canvas(path, pagesize=A4)
        w, h = A4
        y = h - 20*mm

        # Judul
        c.setFont("Helvetica-Bold", 16); c.drawString(20*mm, y, f"Laporan Harian — {data['date']}"); y -= 10*mm
        s = data["summary"]
        c.setFont("Helvetica", 11)
        c.drawString(20*mm, y, f"Total transaksi: {s['count']}"); y -= 6*mm
        c.drawString(20*mm, y, f"Total pendapatan: Rp {s['sum']:,}"); y -= 6*mm
        c.drawString(20*mm, y, f"MOBIL: {s['by_vehicle']['MOBIL']['count']} (Rp {s['by_vehicle']['MOBIL']['sum']:,})"); y -= 6*mm
        c.drawString(20*mm, y, f"MOTOR: {s['by_vehicle']['MOTOR']['count']} (Rp {s['by_vehicle']['MOTOR']['sum']:,})"); y -= 10*mm

        # Tabel
        table_data = [["Waktu", "Plat", "Tipe", "Metode", "Nominal (Rp)"]]
        for p in data["payments"]:
            t_local = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p["paid_at_utc"]))
            table_data.append([t_local, p["plate"], p["vehicle_type"], p["method"], f"{p['amount']:,}"])

        tbl = Table(table_data, colWidths=[38*mm, 28*mm, 18*mm, 22*mm, 32*mm])
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0b5')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('GRID', (0,0), (-1,-1), 0.25, colors.grey),
            ('FONTSIZE', (0,1), (-1,-1), 9),
            ('ALIGN', (4,1), (4,-1), 'RIGHT'),
        ]))
        tw, th = tbl.wrapOn(c, w-40*mm, y-20*mm)
        if th > y-20*mm:
            max_rows = max(1, int((y-25*mm)/18))
            tbl._argW = [38*mm, 28*mm, 18*mm, 22*mm, 32*mm]
            tbl = Table(table_data[:max_rows], colWidths=tbl._argW)
            tbl.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0b5')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 10),
                ('GRID', (0,0), (-1,-1), 0.25, colors.grey),
                ('FONTSIZE', (0,1), (-1,-1), 9),
                ('ALIGN', (4,1), (4,-1), 'RIGHT'),
            ]))
            tw, th = tbl.wrapOn(c, w-40*mm, y-20*mm)
        tbl.drawOn(c, 20*mm, y-th)
        c.showPage(); c.save()
        QMessageBox.information(self, "OK", f"PDF tersimpan: {path}")

    def export_docx(self):
        data = self._ensure_report()
        if not data: return
        try:
            from docx import Document
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except Exception:
            QMessageBox.warning(self, "Info", "Package 'python-docx' belum terpasang.\nJalankan: pip install python-docx")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Simpan Word", f"laporan_{data['date']}.docx", "Word (*.docx)")
        if not path: return

        doc = Document()
        h = doc.add_heading(f"Laporan Harian — {data['date']}", 1)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT

        s = data["summary"]
        p = doc.add_paragraph()
        p.add_run(f"Total transaksi: {s['count']}\n").bold = True
        p.add_run(f"Total pendapatan: Rp {s['sum']:,}\n")
        p.add_run(f"MOBIL: {s['by_vehicle']['MOBIL']['count']} transaksi (Rp {s['by_vehicle']['MOBIL']['sum']:,})\n")
        p.add_run(f"MOTOR: {s['by_vehicle']['MOTOR']['count']} transaksi (Rp {s['by_vehicle']['MOTOR']['sum']:,})\n")

        doc.add_paragraph("Daftar pembayaran:")
        table = doc.add_table(rows=1, cols=5)
        hdr = table.rows[0].cells
        hdr[0].text = "Waktu"; hdr[1].text = "Plat"; hdr[2].text = "Tipe"; hdr[3].text = "Metode"; hdr[4].text = "Nominal (Rp)"
        for pmt in data["payments"]:
            row = table.add_row().cells
            t_local = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(pmt["paid_at_utc"]))
            row[0].text = t_local
            row[1].text = pmt["plate"]
            row[2].text = pmt["vehicle_type"]
            row[3].text = pmt["method"]
            row[4].text = f"{pmt['amount']:,}"

        doc.save(path)
        QMessageBox.information(self, "OK", f"Word tersimpan: {path}")

# =========================
# Main
# =========================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_theme(app)           # <<— tema langsung aktif di sini
    ensure_user_table()

    login = LoginDialog()
    if login.exec() != QDialog.Accepted or not login.logged_user:
        sys.exit(0)

    w = DesktopApp()
    w.setWindowTitle(f"ValetLite+ — Operator Desktop (login: {login.logged_user})")
    w.show()
    sys.exit(app.exec())