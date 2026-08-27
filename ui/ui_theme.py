import os
from PySide6.QtGui import QPalette, QColor

def apply(app, qss_filename: str = "style.qss") -> bool:
    """
    Terapkan tema gelap + load QSS eksternal.
    Return True kalau QSS berhasil dibaca & diterapkan.
    """
    # ---- Fusion + dark palette (selalu jalan tanpa install apa pun) ----
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(11, 16, 32))        # #0b1020
    pal.setColor(QPalette.WindowText, QColor(238, 242, 255)) # #eef2ff
    pal.setColor(QPalette.Base, QColor(13, 19, 38))          # #0d1326
    pal.setColor(QPalette.AlternateBase, QColor(16, 23, 44)) # #10172c
    pal.setColor(QPalette.Text, QColor(238, 242, 255))
    pal.setColor(QPalette.Button, QColor(16, 23, 44))
    pal.setColor(QPalette.ButtonText, QColor(238, 242, 255))
    pal.setColor(QPalette.Highlight, QColor(55, 177, 255))   # aksen biru
    pal.setColor(QPalette.HighlightedText, QColor(14, 22, 40))
    app.setPalette(pal)

    # ---- Load QSS dari file (opsional) ----
    qss_path = _resolve_qss_path(qss_filename)
    loaded = False
    if qss_path and os.path.exists(qss_path):
        try:
            with open(qss_path, "r", encoding="utf-8") as f:
                qss = f.read()
            app.setStyleSheet(qss)
            loaded = True
            print(f"[ui_theme] QSS loaded: {qss_path}")
        except Exception as e:
            print(f"[ui_theme] Failed to read QSS: {qss_path} -> {e}")
    else:
        print(f"[ui_theme] QSS not found at: {qss_path}")

    # Fallback minimal agar kelihatan beda walau QSS gagal
    if not loaded:
        app.setStyleSheet("""
            QPushButton { 
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #00d084, stop:1 #37b1ff);
                border:none; color:white; padding:10px 14px; border-radius:10px; font-weight:600;
            }
            QLineEdit, QTextEdit, QComboBox, QTableWidget, QPlainTextEdit {
                background:#0d1326; border:1px solid #1e2746; border-radius:10px; padding:8px;
            }
            QDialog, QWidget { background-color: #0b1020; color:#eef2ff; }
        """)
        print("[ui_theme] Applied minimal inline stylesheet fallback.")

    return loaded


def _resolve_qss_path(qss_filename: str) -> str | None:
    """
    Cari file QSS di:
      1) folder modul ini (ui/)
      2) current working directory (fallback)
    """
    here = os.path.dirname(os.path.abspath(__file__))
    p1 = os.path.join(here, qss_filename)
    if os.path.exists(p1):
        return p1
    p2 = os.path.join(os.getcwd(), qss_filename)
    if os.path.exists(p2):
        return p2
    return p1  # default target (berguna untuk bundling PyInstaller)
