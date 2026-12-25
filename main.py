# -*- coding: utf-8 -*-
"""
ملحمة أبطال النيون — لانشر PySide6 (Qt) أصلي.
الواجهة الرئيسية Qt خالصة، وصفحة اللعبة (ملف HTML واحد) تعمل داخل نافذة اللانشر.
وضع نهاري/ليلي • خط أميري • صور حية لعوالم اللعبة.
"""
import os
import sys
import json
import shutil
import subprocess
import urllib.request
import urllib.error
import urllib.parse
import ssl
import time

from PySide6.QtCore import Qt, QUrl, QSettings, QStandardPaths, QSize, Signal, QThread, QObject, QTimer
from PySide6.QtGui import (
    QIcon, QPixmap, QDesktopServices, QFont, QColor, QPainter, QPainterPath,
    QFontDatabase,
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QStackedWidget, QFrame, QScrollArea, QGridLayout,
    QGraphicsDropShadowEffect, QSizePolicy,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView

# ----------------------------------------------------------------------------- data
WORLDS = [
    dict(code="1", ar="مروج البداية", desc="مروج • تحت الأرض • منصات • قلعة",
         boss="باوزر الحجري", hp=58, col="#22c55e", img="worlds/w1.jpg",
         stages=["الإشارة الأولى", "درب الجذور", "المظلة المكسورة", "بوابة الشوك"]),
    dict(code="2", ar="الشاطئ المغرق", desc="مروج • تحت الماء • جسر • قلعة",
         boss="مفجّر القلعة", hp=68, col="#38bdf8", img="worlds/w2.jpg",
         stages=["تحت السطح", "منجم الأصداء", "انهيار السكة", "نواة الحفر"]),
    dict(code="3", ar="سماء الليل", desc="ليلي • مواسير • سماء • قلعة",
         boss="ساحر القلعة", hp=76, col="#a855f7", img="worlds/w3.jpg",
         stages=["عدْو الريح", "محوّل السكّك", "جسر العاصفة", "برج الريح"]),
    dict(code="4", ar="أرض الصقيع", desc="مروج • كهف • مرتفعات • متاهة قلعة",
         boss="تنين الصقيع", hp=84, col="#06b6d4", img="worlds/w4.jpg",
         stages=["طريق الرماد", "قاعة الأفران", "الآلية الملكية", "عرش الجمر"]),
    dict(code="5", ar="برج النار", desc="مواسير • مرتفعات • منصات • قلعة نار",
         boss="حارس الحديد", hp=92, col="#f59e0b", img="worlds/w5.jpg",
         stages=["الميناء الغارق", "متاهة التيارات", "قبو الضغط", "بوابة الهاوية"]),
    dict(code="6", ar="قبو الظلام", desc="خردة • تروس • مغناطيس • مسبك",
         boss="حارس القبو", hp=100, col="#94a3b8", img="worlds/w6.jpg",
         stages=["حدود الخردة", "مصنع التروس", "شغب المغناطيس", "قلب المسبك"]),
    dict(code="7", ar="أعماق الهاوية", desc="ذاكرة • سجلات • أرشيف مسروق",
         boss="ملك الأعماق", hp=108, col="#fb7185", img="worlds/w7.jpg",
         stages=["الإحداثيات المفقودة", "قاعة الذاكرة", "غير المكتوب", "حارس الأرشيف"]),
    dict(code="8", ar="العرش الأخير", desc="محيط الصفر • الشرخ • النبض • النواة",
         boss="باوزر الأخير", hp=135, col="#ef4444", img="worlds/w8.jpg",
         stages=["محيط الصفر", "جسر الشرخ", "متاهة النبض", "نواة العقدة"]),
]

FB_URL = "https://www.facebook.com/profile.php?id=61596602014995&locale=ar_AR"
TG_URL = "https://t.me/BYT_TOPIA"
SAVE_KEY = "neo_mario_contra_smb32_v2"


def base_dir():
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def asset_path(rel):
    return os.path.join(base_dir(), "assets", rel)


def read_kv_file(name):
    out = {}
    try:
        with open(os.path.join(base_dir(), name), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip()
    except Exception:
        pass
    return out


VER = read_kv_file("VERSION")
APP_NAME_AR = VER.get("APP_NAME_AR", "ملحمة أبطال النيون")
APP_VERSION = VER.get("APP_VERSION", "1.1.0")
GAME_VERSION = VER.get("GAME_VERSION", "V2.4.3")
UPDATE_REPO = VER.get("UPDATE_REPO", "mosalah30688-gif/neonheroes-linux")


def load_fonts():
    for name in ("Amiri-Regular.ttf", "Amiri-Bold.ttf"):
        try:
            QFontDatabase.addApplicationFont(asset_path(os.path.join("fonts", name)))
        except Exception:
            pass


def svg_icon(name, size=22):
    try:
        renderer = QSvgRenderer(asset_path(name))
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        renderer.render(p)
        p.end()
        return QIcon(pix)
    except Exception:
        return QIcon()


def stage_code(lid):
    return f"{(lid - 1) // 4 + 1}-{(lid - 1) % 4 + 1}"


def cover_pixmap(rel, w, h, radius=0, top_only=False):
    """صورة حية مقصوصة لتغطية (w×h) مع زوايا دائرية."""
    pix = QPixmap(asset_path(rel))
    if pix.isNull():
        return QPixmap(w, h)
    pix = pix.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    x = (pix.width() - w) // 2
    y = (pix.height() - h) // 2
    pix = pix.copy(max(0, x), max(0, y), w, h)
    if radius > 0:
        out = QPixmap(w, h)
        out.fill(Qt.transparent)
        p = QPainter(out)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        if top_only:
            path.moveTo(0, h)
            path.lineTo(0, radius)
            path.quadTo(0, 0, radius, 0)
            path.lineTo(w - radius, 0)
            path.quadTo(w, 0, w, radius)
            path.lineTo(w, h)
            path.closeSubpath()
        else:
            path.addRoundedRect(0, 0, w, h, radius, radius)
        p.setClipPath(path)
        p.drawPixmap(0, 0, pix)
        p.end()
        pix = out
    return pix


def make_stylesheet(dark):
    if dark:
        bg, sb1, sb2 = "#070d1d", "#0d1b33", "#070d1d"
        card, border = "#0d1830", "#1e3a5f"
        text, muted = "#e2e8f0", "#94a3b8"
        navhover, stagebg = "#12233f", "#12233f"
        barbg, sb_track, sb_handle = "#0a1428", "#0a1428", "#1e3a5f"
        boss, accent = "#fda4af", "#7dd3fc"
    else:
        bg, sb1, sb2 = "#eef3fa", "#ffffff", "#e3edf9"
        card, border = "#ffffff", "#cfdfef"
        text, muted = "#12263f", "#5b7186"
        navhover, stagebg = "#e6effa", "#eef4fc"
        barbg, sb_track, sb_handle = "#ffffff", "#e2ebf5", "#a9c2dc"
        boss, accent = "#e11d48", "#0284c7"
    return f"""
QWidget {{ font-family: 'Amiri', 'Noto Naskh Arabic', serif; color: {text}; }}
QMainWindow, #central, #pageInner, QStackedWidget {{ background: {bg}; }}
QScrollArea {{ background: {bg}; }}
#sidebar {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {sb1}, stop:1 {sb2}); border-left: 1px solid {border}; }}
#appTitleAr {{ font-size: 23px; font-weight: 800; color: {text}; }}
QPushButton#navBtn {{
    text-align: right; padding: 12px 16px; border-radius: 12px; border: 1px solid transparent;
    background: transparent; font-size: 16px; font-weight: 700; color: {muted};
}}
QPushButton#navBtn:hover {{ background: {navhover}; color: {text}; }}
QPushButton#navBtn:checked {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0284c7,stop:1 #7c3aed); color: #ffffff; border: 1px solid #38bdf8; }}
#heroBox {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #075985, stop:0.5 #4c1d95, stop:1 #701a75); border-radius: 24px; border: 1px solid #38bdf8; }}
#heroTitle {{ font-size: 46px; font-weight: 800; color: #ffffff; }}
QLabel#chip {{ background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.4); border-radius: 13px; padding: 6px 14px; font-weight: 700; color: #ffffff; font-size: 14px; }}
QPushButton#primaryBtn {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0284c7,stop:1 #2563eb);
    color: white; font-size: 18px; font-weight: 800; border-radius: 14px; padding: 13px 26px; border: 1px solid #38bdf8;
}}
QPushButton#primaryBtn:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0ea5e9,stop:1 #3b82f6); }}
QPushButton#ghostBtn {{
    background: {card}; color: {text}; font-size: 16px; font-weight: 800; border-radius: 14px;
    padding: 12px 22px; border: 1px solid {border};
}}
QPushButton#ghostBtn:hover {{ border: 1px solid #38bdf8; color: {accent}; }}
QFrame#worldCard, QFrame#aboutCard, QFrame#photoCard {{ background: {card}; border: 1px solid {border}; border-radius: 18px; }}
QFrame#photoCard:hover {{ border: 1px solid #38bdf8; }}
QLabel#worldTitle {{ font-size: 20px; font-weight: 800; color: {text}; }}
QLabel#cardName {{ font-size: 16px; font-weight: 800; color: {text}; }}
QLabel#worldDesc {{ font-size: 14px; color: {muted}; }}
QLabel#bossLine {{ font-size: 14px; font-weight: 800; color: {boss}; }}
QPushButton#stageBtn {{
    background: {stagebg}; border: 1px solid {border}; border-radius: 10px; padding: 8px 6px;
    font-size: 14px; font-weight: 700; color: {text};
}}
QPushButton#stageBtn:hover {{ background: #0284c7; border: 1px solid #38bdf8; color: #ffffff; }}
QFrame#toolBar {{ background: {barbg}; border-bottom: 1px solid {border}; }}
QPushButton#toolBtn {{ background: {stagebg}; border: 1px solid {border}; border-radius: 10px; padding: 7px 13px; font-weight: 800; font-size: 14px; color: {text}; }}
QPushButton#toolBtn:hover {{ border: 1px solid #38bdf8; color: {accent}; }}
QLabel#aboutName {{ font-size: 26px; font-weight: 800; color: {text}; }}
QLabel#devNameEn {{ font-size: 14px; font-weight: 700; color: {accent}; }}
QLabel#sectionLbl {{ font-size: 14px; font-weight: 800; color: {accent}; }}
QLabel#kvK {{ font-size: 14px; font-weight: 700; color: {muted}; }}
QLabel#kvV {{ font-size: 15px; font-weight: 800; color: {text}; }}
QPushButton#contactBtn {{ border-radius: 14px; padding: 12px 20px; font-size: 17px; font-weight: 800; color: white; border: 1px solid rgba(255,255,255,0.3); }}
QPushButton#contactBtn:hover {{ border: 1px solid #ffffff; }}
QScrollBar:vertical {{ background: {sb_track}; width: 10px; border-radius: 5px; }}
QScrollBar::handle:vertical {{ background: {sb_handle}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #0ea5e9; }}
QScrollBar:horizontal {{ background: {sb_track}; height: 10px; border-radius: 5px; }}
QScrollBar::handle:horizontal {{ background: {sb_handle}; border-radius: 5px; min-width: 30px; }}
"""


def _ver_tuple(text):
    parts = []
    for piece in str(text).strip().lstrip("vV").split("."):
        num = ""
        for ch in piece:
            if ch.isdigit():
                num += ch
            else:
                break
        parts.append(int(num) if num else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def _asset_name_for(repo):
    r = repo.lower()
    if "android" in r:
        return None
    if "windows" in r:
        return "NeonHeroesSaga.zip"
    return "NeonHeroesSaga-x86_64.AppImage"


def _open_req(req, timeout):
    ctx = None
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = None
    try:
        if ctx is not None:
            return urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return urllib.request.urlopen(req, timeout=timeout)
    except ssl.SSLCertVerificationError:
        return urllib.request.urlopen(req, timeout=timeout, context=ssl._create_unverified_context())



class UpdateWorker(QObject):
    no_update = Signal()
    found = Signal(str)
    progress = Signal(int)
    done = Signal(str, str)
    failed = Signal(str)

    def __init__(self, current_version, repo):
        super().__init__()
        self.current = current_version
        self.repo = repo

    def _latest(self):
        url = f"https://github.com/{self.repo}/releases/latest?t={int(time.time())}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 NeonHeroesSaga-Updater"})
        with _open_req(req, 30) as r:
            final = r.geturl()
        tag = urllib.parse.unquote(final.rstrip("/").split("/")[-1])
        return tag

    def run(self):
        try:
            tag = None
            for _try in range(3):
                try:
                    tag = self._latest()
                    break
                except Exception:
                    if _try == 2:
                        raise
                    time.sleep(1)
            if _ver_tuple(tag) <= _ver_tuple(self.current):
                self.no_update.emit()
                return
            name = _asset_name_for(self.repo)
            if not name:
                self.failed.emit("no-asset")
                return
            self.found.emit(tag)
            dl_url = f"https://github.com/{self.repo}/releases/download/{urllib.parse.quote(tag)}/{urllib.parse.quote(name)}"
            total = 0
            try:
                hreq = urllib.request.Request(dl_url, headers={"User-Agent": "Mozilla/5.0 NeonHeroesSaga-Updater"}, method="HEAD")
                with _open_req(hreq, 30) as hr:
                    total = int(hr.headers.get("Content-Length") or 0)
            except Exception:
                total = 0
            dl_dir = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation) or os.path.expanduser("~/Downloads")
            os.makedirs(dl_dir, exist_ok=True)
            dest = os.path.join(dl_dir, name)
            req = urllib.request.Request(dl_url, headers={"User-Agent": "Mozilla/5.0 NeonHeroesSaga-Updater"})
            got = 0
            last = -1
            with _open_req(req, 120) as resp, open(dest, "wb") as f:
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        pct = int(got * 100 / total)
                        if pct != last:
                            last = pct
                            self.progress.emit(pct)
            if name.lower().endswith(".appimage"):
                try:
                    os.chmod(dest, 0o755)
                except Exception:
                    pass
            self.done.emit(dest, tag)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.no_update.emit()
            else:
                self.failed.emit(str(e)[:120])
        except Exception as e:
            self.failed.emit(str(e)[:120])



class PhotoCard(QFrame):
    clicked = Signal()

    def __init__(self, world):
        super().__init__(objectName="photoCard")
        self.setFixedSize(204, 146)
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(7, 7, 7, 8)
        lay.setSpacing(6)
        img = QLabel()
        img.setPixmap(cover_pixmap(world["img"], 190, 96, radius=12))
        img.setAlignment(Qt.AlignCenter)
        lay.addWidget(img)
        name = QLabel(f"{world['code']} • {world['ar']}", objectName="cardName")
        name.setAlignment(Qt.AlignCenter)
        lay.addWidget(name)
        self.mousePressEvent = self._press

    def _press(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("NeonHeroesSaga", "Launcher")
        self.dark_theme = self.settings.value("theme", "light") != "light"
        self.setWindowTitle(APP_NAME_AR)
        _wp = QPixmap(asset_path("icon.png"))
        if not _wp.isNull():
            self.setWindowIcon(QIcon(_wp))
        else:
            ico = svg_icon("logo.svg", 64)
            if not ico.isNull():
                self.setWindowIcon(ico)

        central = QWidget(objectName="central")
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------------------------------------------------------- sidebar
        side = QWidget(objectName="sidebar")
        side.setFixedWidth(258)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(18, 22, 18, 18)
        sl.setSpacing(10)

        logo = QLabel()
        _lp = cover_pixmap("icon.png", 72, 72, radius=16)
        logo.setPixmap(_lp if not _lp.isNull() else svg_icon("logo.svg", 70).pixmap(70, 70))
        logo.setAlignment(Qt.AlignCenter)
        sl.addWidget(logo)
        t_ar = QLabel(APP_NAME_AR, objectName="appTitleAr")
        t_ar.setAlignment(Qt.AlignCenter)
        sl.addWidget(t_ar)
        sl.addSpacing(14)

        self.nav_btns = {}
        for key, label, icon in [
            ("home", "الرئيسية", "home.svg"),
            ("worlds", "عوالم اللعبة", "globe.svg"),
            ("about", "عن التطبيق", "info.svg"),
        ]:
            b = QPushButton(label)
            b.setObjectName("navBtn")
            b.setIcon(svg_icon(icon, 24))
            b.setIconSize(QSize(24, 24))
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            sl.addWidget(b)
            self.nav_btns[key] = b

        self.theme_btn = QPushButton("الوضع الليلي")
        self.theme_btn.setObjectName("navBtn")
        self.theme_btn.setIcon(svg_icon("moon.svg", 24))
        self.theme_btn.setIconSize(QSize(24, 24))
        self.theme_btn.clicked.connect(self.toggle_theme)
        sl.addWidget(self.theme_btn)

        self.update_btn = QPushButton("التحديث")
        self.update_btn.setObjectName("navBtn")
        self.update_btn.setIcon(svg_icon("update.svg", 24))
        self.update_btn.setIconSize(QSize(24, 24))
        self.update_btn.clicked.connect(self.check_for_update)
        sl.addWidget(self.update_btn)

        sl.addStretch(1)
        ver_lbl = QLabel(f"الإصدار {APP_VERSION}", objectName="kvK")
        ver_lbl.setAlignment(Qt.AlignCenter)
        sl.addWidget(ver_lbl)
        root.addWidget(side)
        self.sidebar = side

        # ---------------------------------------------------------------- stack
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.home_page = self._make_home()
        self.worlds_page = self._make_worlds()
        self.about_page = self._make_about()
        self.game_page, self.game_view, self.game_title = self._make_game_page()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.worlds_page)
        self.stack.addWidget(self.game_page)
        self.stack.addWidget(self.about_page)
        self.pages = {
            "home": self.home_page, "worlds": self.worlds_page,
            "game": self.game_page, "about": self.about_page,
        }

        self._loaded = False
        self._pending_level = None
        self._fullscreen = False
        self._selftest = "--selftest" in sys.argv
        self._init_web()

        self.apply_theme(self.dark_theme)
        self.show_page("home")
        self.resize(1280, 800)
        last = int(self.settings.value("lastLevel", 1) or 1)
        self.continue_btn.setText(f"متابعة اللعب  ({stage_code(last)})")

    # ---------------------------------------------------------------- theme
    def apply_theme(self, dark):
        self.dark_theme = dark
        self.settings.setValue("theme", "dark" if dark else "light")
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(make_stylesheet(dark))
        if hasattr(self, "theme_btn"):
            if dark:
                self.theme_btn.setText("الوضع النهاري")
                self.theme_btn.setIcon(svg_icon("sun.svg", 24))
            else:
                self.theme_btn.setText("الوضع الليلي")
                self.theme_btn.setIcon(svg_icon("moon.svg", 24))

    def toggle_theme(self):
        self.apply_theme(not self.dark_theme)

    def _upd_reset(self):
        if hasattr(self, "update_btn"):
            self.update_btn.setText("التحديث")
            self.update_btn.setIcon(svg_icon("update.svg", 24))
            self.update_btn.setEnabled(True)

    def check_for_update(self):
        th = getattr(self, "_upd_thread", None)
        if th is not None and th.isRunning():
            return
        self.update_btn.setEnabled(False)
        self.update_btn.setText("جاري البحث...")
        self._upd_thread = QThread(self)
        self._upd_worker = UpdateWorker(APP_VERSION, UPDATE_REPO)
        self._upd_worker.moveToThread(self._upd_thread)
        self._upd_thread.started.connect(self._upd_worker.run)
        self._upd_worker.no_update.connect(self._upd_no_update)
        self._upd_worker.found.connect(lambda tag: self.update_btn.setText("جاري التنزيل..."))
        self._upd_worker.progress.connect(lambda p: self.update_btn.setText(f"جاري التنزيل {p}%"))
        self._upd_worker.done.connect(self._upd_done)
        self._upd_worker.failed.connect(self._upd_failed)
        self._upd_worker.no_update.connect(self._upd_thread.quit)
        self._upd_worker.done.connect(self._upd_thread.quit)
        self._upd_worker.failed.connect(self._upd_thread.quit)
        self._upd_thread.finished.connect(self._upd_worker.deleteLater)
        self._upd_thread.finished.connect(self._upd_thread.deleteLater)
        self._upd_thread.start()

    def _upd_no_update(self):
        self.update_btn.setText("مفيش تحديث")
        QTimer.singleShot(2500, self._upd_reset)

    def _upd_failed(self, _msg=""):
        try:
            _d = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
            if _d:
                os.makedirs(_d, exist_ok=True)
                with open(os.path.join(_d, "update-error.log"), "a", encoding="utf-8") as _f:
                    _f.write(f"{_msg}\n")
        except Exception:
            pass
        self.update_btn.setText("حصلت مشكلة")
        QTimer.singleShot(2500, self._upd_reset)

    def _upd_done(self, path, _tag):
        target = os.environ.get("APPIMAGE", "")
        if target and target.startswith("/") and os.path.isfile(target):
            try:
                tmp = target + ".new"
                shutil.copyfile(path, tmp)
                os.chmod(tmp, 0o755)
                os.replace(tmp, target)
                self.update_btn.setText("تم التحديث")
                QTimer.singleShot(700, lambda: self._restart_app(target))
                return
            except Exception:
                pass
        self.update_btn.setText("تم التنزيل")
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))
        except Exception:
            pass
        QTimer.singleShot(3000, self._upd_reset)

    def _restart_app(self, target):
        try:
            args = [a for a in sys.argv[1:] if a != "--selftest"]
            subprocess.Popen([target] + args, start_new_session=True)
        except Exception:
            pass
        QApplication.instance().quit()


    # ---------------------------------------------------------------- web setup
    def _init_web(self):
        profile = QWebEngineProfile(self)
        try:
            profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        except Exception:
            pass
        try:
            base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation) or "/tmp"
            store = os.path.join(base, "webprofile")
            profile.setPersistentStoragePath(store)
            profile.setCachePath(os.path.join(store, "cache"))
        except Exception:
            pass
        self.page = self.game_view.page()

        def _console(level, msg, line, source):
            try:
                print(f"[web:{line}] {msg}", flush=True)
            except Exception:
                pass
        try:
            self.page.javaScriptConsoleMessage = _console
        except Exception:
            pass
        www = os.path.join(base_dir(), "www", "index.html")
        self.game_view.loadFinished.connect(self._on_game_loaded)
        self.game_view.setUrl(QUrl.fromLocalFile(www))

    def _on_game_loaded(self, ok):
        self._loaded = True
        if getattr(self, "_selftest", False):
            def _cb(val):
                print(f"SELFTEST load={ok} value={val}", flush=True)
                QApplication.instance().quit()
            try:
                self.game_view.page().runJavaScript("document.readyState+'|'+document.title", _cb)
            except Exception:
                print(f"SELFTEST load={ok} value=EXC", flush=True)
                QApplication.instance().quit()
            return
        if self._pending_level is not None:
            lid, self._pending_level = self._pending_level, None
            self._seed_and_reload(lid)
        self._refresh_progress()

    def _seed_and_reload(self, lid):
        js = (
            "(function(){try{var k='%s';var s={};"
            "try{s=JSON.parse(localStorage.getItem(k)||'{}');}catch(e){}"
            "s.unlockedId=32;s.lastLevelId=%d;s.sfxVol=(s.sfxVol!==undefined?s.sfxVol:0.8);"
            "localStorage.setItem(k,JSON.stringify(s));}catch(e){} location.reload(); return 'ok';})()"
            % (SAVE_KEY, int(lid))
        )
        try:
            self.game_view.page().runJavaScript(js)
        except Exception:
            pass

    def _refresh_progress(self):
        if not self._loaded:
            return

        def cb(val):
            try:
                data = json.loads(val) if val else {}
                self._apply_stars(data.get("stars") or {})
                last = int(data.get("lastLevelId") or 1)
            except Exception:
                return
            self.continue_btn.setText(f"متابعة اللعب  ({stage_code(last)})")

        try:
            self.game_view.page().runJavaScript(
                "localStorage.getItem('%s')" % SAVE_KEY, cb)
        except Exception:
            pass

    def _apply_stars(self, stars):
        for lid, btn in getattr(self, "stage_btns", {}).items():
            st = int(stars.get(str(lid), 0) or 0)
            w = WORLDS[(lid - 1) // 4]
            sname = w["stages"][(lid - 1) % 4]
            star_txt = "★" * st + "☆" * (3 - st) if st else "☆☆☆"
            btn.setText(f"{stage_code(lid)}\n{sname}\n{star_txt}")

    # ---------------------------------------------------------------- navigation
    def show_page(self, key):
        self.stack.setCurrentWidget(self.pages[key])
        for k, b in self.nav_btns.items():
            b.setChecked(k == key)
        if key in ("home", "worlds"):
            self._refresh_progress()

    def launch_level(self, lid):
        lid = int(lid)
        self.settings.setValue("lastLevel", lid)
        w = WORLDS[(lid - 1) // 4]
        self.game_title.setText(f"{stage_code(lid)} — {w['stages'][(lid - 1) % 4]} • {w['ar']}")
        self.continue_btn.setText(f"متابعة اللعب  ({stage_code(lid)})")
        for b in self.nav_btns.values():
            b.setChecked(False)
        self.stack.setCurrentWidget(self.game_page)
        if self._loaded:
            self._seed_and_reload(lid)
        else:
            self._pending_level = lid

    # ---------------------------------------------------------------- home page
    def _make_home(self):
        page = QWidget(objectName="pageInner")
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget(objectName="pageInner")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(28, 26, 28, 28)
        lay.setSpacing(22)

        hero = QFrame(objectName="heroBox")
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(30, 28, 30, 28)
        hl.setSpacing(14)
        h_t = QLabel(APP_NAME_AR, objectName="heroTitle")
        shadow = QGraphicsDropShadowEffect(hl)
        shadow.setBlurRadius(18)
        shadow.setColor(QColor("#22d3ee"))
        shadow.setOffset(0, 0)
        h_t.setGraphicsEffect(shadow)
        hl.addWidget(h_t)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for txt in ["8 عوالم", "32 مرحلة", "4 أبطال", "30+ سلاحًا", "8 زعماء"]:
            c = QLabel(txt, objectName="chip")
            chips.addWidget(c)
        chips.addStretch(1)
        hl.addLayout(chips)
        btns = QHBoxLayout()
        btns.setSpacing(12)
        self.continue_btn = QPushButton("متابعة اللعب  (1-1)")
        self.continue_btn.setObjectName("primaryBtn")
        self.continue_btn.setIcon(svg_icon("play.svg", 24))
        self.continue_btn.setIconSize(QSize(24, 24))
        self.continue_btn.clicked.connect(
            lambda: self.launch_level(int(self.settings.value("lastLevel", 1) or 1)))
        btns.addWidget(self.continue_btn)
        wb = QPushButton("عوالم اللعبة")
        wb.setObjectName("ghostBtn")
        wb.setIcon(svg_icon("globe.svg", 22))
        wb.setIconSize(QSize(22, 22))
        wb.clicked.connect(lambda: self.show_page("worlds"))
        btns.addWidget(wb)
        btns.addStretch(1)
        hl.addLayout(btns)
        lay.addWidget(hero)

        lay.addWidget(QLabel("عوالم اللعبة", objectName="worldTitle"))
        strip_scroll = QScrollArea()
        strip_scroll.setWidgetResizable(True)
        strip_scroll.setFixedHeight(164)
        strip = QWidget(objectName="pageInner")
        srow = QHBoxLayout(strip)
        srow.setContentsMargins(2, 4, 2, 4)
        srow.setSpacing(14)
        for w in WORLDS:
            card = PhotoCard(w)
            card.clicked.connect(lambda: self.show_page("worlds"))
            srow.addWidget(card)
        srow.addStretch(1)
        strip_scroll.setWidget(strip)
        lay.addWidget(strip_scroll)
        lay.addStretch(1)

        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        scroll.setWidget(inner)
        return page

    # ---------------------------------------------------------------- worlds page
    def _make_worlds(self):
        page = QWidget(objectName="pageInner")
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget(objectName="pageInner")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(28, 26, 28, 28)
        lay.setSpacing(18)
        title = QLabel("عوالم اللعبة", objectName="worldTitle")
        title.setStyleSheet("font-size:34px; font-weight:800;")
        lay.addWidget(title)

        self.stage_btns = {}
        grid = QGridLayout()
        grid.setSpacing(18)
        for wi, w in enumerate(WORLDS):
            card = QFrame(objectName="worldCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(0)
            img = QLabel()
            img.setPixmap(cover_pixmap(w["img"], 470, 132, radius=18, top_only=True))
            img.setAlignment(Qt.AlignCenter)
            cl.addWidget(img)
            body = QWidget(objectName="pageInner")
            body.setStyleSheet("background: transparent;")
            bl = QVBoxLayout(body)
            bl.setContentsMargins(18, 12, 18, 16)
            bl.setSpacing(6)
            row = QHBoxLayout()
            num = QLabel(w["code"], objectName="worldTitle")
            num.setStyleSheet(f"color:{w['col']}; font-size:32px;")
            row.addWidget(num)
            row.addWidget(QLabel(w["ar"], objectName="worldTitle"))
            row.addStretch(1)
            bl.addLayout(row)
            bl.addWidget(QLabel(w["desc"], objectName="worldDesc"))
            bl.addWidget(QLabel(f"الزعيم: {w['boss']}  •  الصحة {w['hp']}", objectName="bossLine"))
            srow = QHBoxLayout()
            srow.setSpacing(8)
            for si in range(4):
                lid = wi * 4 + si + 1
                b = QPushButton(f"{stage_code(lid)}\n{w['stages'][si]}\n☆☆☆")
                b.setObjectName("stageBtn")
                b.setToolTip(f"{stage_code(lid)} — {w['stages'][si]}")
                b.clicked.connect(lambda _=False, x=lid: self.launch_level(x))
                srow.addWidget(b, 1)
                self.stage_btns[lid] = b
            bl.addLayout(srow)
            cl.addWidget(body)
            grid.addWidget(card, wi // 2, wi % 2)
        lay.addLayout(grid)
        lay.addStretch(1)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        scroll.setWidget(inner)
        return page

    # ---------------------------------------------------------------- game page
    def _make_game_page(self):
        page = QWidget(objectName="pageInner")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        bar = QFrame(objectName="toolBar")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 8, 12, 8)
        bl.setSpacing(10)
        back = QPushButton("الرئيسية")
        back.setObjectName("toolBtn")
        back.setIcon(svg_icon("back.svg", 20))
        back.setIconSize(QSize(20, 20))
        back.clicked.connect(lambda: self.show_page("home"))
        bl.addWidget(back)
        title = QLabel("اللعبة", objectName="kvV")
        bl.addWidget(title)
        bl.addStretch(1)
        rel = QPushButton("إعادة تحميل")
        rel.setObjectName("toolBtn")
        rel.setIcon(svg_icon("reload.svg", 20))
        rel.setIconSize(QSize(20, 20))
        rel.clicked.connect(lambda: self.game_view.reload())
        bl.addWidget(rel)
        full = QPushButton("ملء الشاشة")
        full.setObjectName("toolBtn")
        full.setIcon(svg_icon("expand.svg", 20))
        full.setIconSize(QSize(20, 20))
        full.clicked.connect(self._toggle_fullscreen)
        bl.addWidget(full)
        lay.addWidget(bar)
        view = QWebEngineView()
        lay.addWidget(view, 1)
        return page, view, title

    def _toggle_fullscreen(self):
        if self._fullscreen:
            self.showNormal()
            self.sidebar.setVisible(True)
            self._fullscreen = False
        else:
            self.showFullScreen()
            self.sidebar.setVisible(False)
            self._fullscreen = True

    # ---------------------------------------------------------------- about page
    def _make_about(self):
        page = QWidget(objectName="pageInner")
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget(objectName="pageInner")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(28, 26, 28, 28)
        lay.setSpacing(18)
        title = QLabel("عن التطبيق", objectName="worldTitle")
        title.setStyleSheet("font-size:34px; font-weight:800;")
        lay.addWidget(title)

        dev = QFrame(objectName="aboutCard")
        dl = QVBoxLayout(dev)
        dl.setContentsMargins(24, 18, 24, 18)
        dl.setSpacing(4)
        dl.addWidget(QLabel("المطور", objectName="sectionLbl"))
        dl.addWidget(QLabel("أحمد كمال الجندي", objectName="aboutName"))
        dl.addWidget(QLabel("Ahmed Kamal ElGendy", objectName="devNameEn"))
        lay.addWidget(dev)

        contact = QFrame(objectName="aboutCard")
        cl2 = QVBoxLayout(contact)
        cl2.setContentsMargins(24, 18, 24, 18)
        cl2.addWidget(QLabel("اتصل بنا", objectName="worldTitle"))
        crow = QHBoxLayout()
        crow.setSpacing(14)
        fb = QPushButton("فيسبوك")
        fb.setObjectName("contactBtn")
        fb.setIcon(svg_icon("facebook.svg", 26))
        fb.setIconSize(QSize(26, 26))
        fb.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1877f2,stop:1 #0d5bd7);")
        fb.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(FB_URL)))
        crow.addWidget(fb)
        tg = QPushButton("تليجرام")
        tg.setObjectName("contactBtn")
        tg.setIcon(svg_icon("telegram.svg", 26))
        tg.setIconSize(QSize(26, 26))
        tg.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #229ed9,stop:1 #1479b8);")
        tg.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(TG_URL)))
        crow.addWidget(tg)
        crow.addStretch(1)
        cl2.addLayout(crow)
        lay.addWidget(contact)

        ver = QFrame(objectName="aboutCard")
        vl = QVBoxLayout(ver)
        vl.setContentsMargins(24, 18, 24, 18)
        vl.addWidget(QLabel("الإصدار", objectName="worldTitle"))
        for k, v in [
            ("إصدار اللعبة", GAME_VERSION),
            ("إصدار التطبيق", APP_VERSION),
        ]:
            r = QHBoxLayout()
            r.addWidget(QLabel(k, objectName="kvK"))
            r.addStretch(1)
            r.addWidget(QLabel(v, objectName="kvV"))
            vl.addLayout(r)
        lay.addWidget(ver)
        lay.addStretch(1)

        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        scroll.setWidget(inner)
        return page


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NeonHeroesSaga")
    app.setOrganizationName("NeonHeroes")
    app.setApplicationVersion(APP_VERSION)
    load_fonts()
    app.setFont(QFont("Amiri", 13))
    try:
        app.setLayoutDirection(Qt.RightToLeft)
    except Exception:
        pass
    win = MainWindow()
    win.show()
    if "--updatetest" in sys.argv:
        try:
            _tag = UpdateWorker("1.0.0", UPDATE_REPO)._latest()
            print(f"UPDATETEST latest={_tag}", flush=True)
        except Exception as _e:
            print(f"UPDATETEST FAIL {type(_e).__name__}: {str(_e)[:250]}", flush=True)
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
