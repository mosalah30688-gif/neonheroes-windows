# -*- coding: utf-8 -*-
"""
Neon Heroes Saga — ملحمة أبطال النيون
Native PySide6 (Qt) launcher for the game (single-file HTML build in www/).

Interface: 100% native PySide6/Qt widgets (no Electron, no external browser).
The game page itself is hosted by Qt's own engine inside the PySide6 window
(the game ships as one self-contained HTML file).

Update fingerprint policy:
- Routine updates  -> new BUILD_STAMP, same program (same APP_SLUG).
- Fundamental update (major bump in VERSION) -> new APP_SLUG = brand-new
  program installed side-by-side with the old one.
"""
import os
import sys
import json

from PySide6.QtCore import Qt, QUrl, QSettings, QStandardPaths, QSize
from PySide6.QtGui import QIcon, QPixmap, QDesktopServices, QFont, QColor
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
    dict(code="1", ar="مروج البداية", en="Emerald Meadows", desc="مروج • تحت الأرض • منصات • قلعة",
         boss_ar="باوزر الحجري", boss_en="KING BOWSER I", hp=58, col="#22c55e",
         stages=["الإشارة الأولى", "درب الجذور", "المظلة المكسورة", "بوابة الشوك"]),
    dict(code="2", ar="الشاطئ المغرق", en="Sunken Coast", desc="مروج • تحت الماء • جسر • قلعة",
         boss_ar="مفجّر القلعة", boss_en="IGNIS KOOPA", hp=68, col="#38bdf8",
         stages=["تحت السطح", "منجم الأصداء", "انهيار السكة", "نواة الحفر"]),
    dict(code="3", ar="سماء الليل", en="Night Skyway", desc="ليلي • مواسير • سماء • قلعة",
         boss_ar="ساحر القلعة", boss_en="MAGUS KOOPA", hp=76, col="#a855f7",
         stages=["عدْو الريح", "محوّل السكّك", "جسر العاصفة", "برج الريح"]),
    dict(code="4", ar="أرض الصقيع", en="Frostlands", desc="مروج • كهف • مرتفعات • متاهة قلعة",
         boss_ar="تنين الصقيع", boss_en="FROST BOWSER", hp=84, col="#06b6d4",
         stages=["طريق الرماد", "قاعة الأفران", "الآلية الملكية", "عرش الجمر"]),
    dict(code="5", ar="برج النار", en="Fire Spire", desc="مواسير • مرتفعات • منصات • قلعة نار",
         boss_ar="حارس الحديد", boss_en="IRON GUARDIAN", hp=92, col="#f59e0b",
         stages=["الميناء الغارق", "متاهة التيارات", "قبو الضغط", "بوابة الهاوية"]),
    dict(code="6", ar="قبو الظلام", en="Crypt of Gloom", desc="خردة • تروس • مغناطيس • مسبك",
         boss_ar="حارس القبو", boss_en="CRYPT BOWSER", hp=100, col="#94a3b8",
         stages=["حدود الخردة", "مصنع التروس", "شغب المغناطيس", "قلب المسبك"]),
    dict(code="7", ar="أعماق الهاوية", en="Abyssal Archive", desc="ذاكرة • سجلات • أرشيف مسروق",
         boss_ar="ملك الأعماق", boss_en="ABYSS KING", hp=108, col="#fb7185",
         stages=["الإحداثيات المفقودة", "قاعة الذاكرة", "غير المكتوب", "حارس الأرشيف"]),
    dict(code="8", ar="العرش الأخير", en="The Final Throne", desc="محيط الصفر • الشرخ • النبض • النواة",
         boss_ar="باوزر الأخير", boss_en="FINAL BOWSER", hp=135, col="#ef4444",
         stages=["محيط الصفر", "جسر الشرخ", "متاهة النبض", "نواة العقدة"]),
]

FB_URL = "https://www.facebook.com/profile.php?id=61596602014995&locale=ar_AR"
TG_URL = "https://t.me/BYT_TOPIA"
SAVE_KEY = "neo_mario_contra_smb32_v2"


def base_dir():
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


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
APP_NAME_EN = VER.get("APP_NAME_EN", "NEON HEROES SAGA")
APP_SLUG = VER.get("APP_SLUG", "neonheroes-saga")
APP_VERSION = VER.get("APP_VERSION", "1.0.0")
GAME_VERSION = VER.get("GAME_VERSION", "V2.4.3")


def build_stamp():
    try:
        with open(os.path.join(base_dir(), "BUILD_STAMP"), encoding="utf-8") as f:
            return f.read().strip() or "source-dev"
    except Exception:
        return "source-dev"


def svg_icon(name, size=22):
    path = os.path.join(base_dir(), "assets", name)
    try:
        renderer = QSvgRenderer(path)
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        from PySide6.QtGui import QPainter
        p = QPainter(pix)
        renderer.render(p)
        p.end()
        return QIcon(pix)
    except Exception:
        return QIcon()


def stage_code(lid):
    return f"{(lid - 1) // 4 + 1}-{(lid - 1) % 4 + 1}"


STYLES = """
QWidget { font-family: 'Noto Sans Arabic', 'Segoe UI', 'DejaVu Sans', sans-serif; color: #e2e8f0; }
QMainWindow, #central, #pageInner, QStackedWidget { background: #070d1d; }
QScrollArea { background: #070d1d; }
#sidebar { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0d1b33, stop:1 #070d1d); border-left: 1px solid #1e3a5f; }
#appTitleAr { font-size: 21px; font-weight: 800; color: #f8fafc; }
#appTitleEn { font-size: 10px; font-weight: 700; color: #38bdf8; letter-spacing: 2px; }
QPushButton#navBtn {
    text-align: right; padding: 12px 16px; border-radius: 12px; border: 1px solid transparent;
    background: transparent; font-size: 15px; font-weight: 700; color: #94a3b8;
}
QPushButton#navBtn:hover { background: #12233f; color: #e2e8f0; }
QPushButton#navBtn:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #075985,stop:1 #0e7490); color: #ffffff; border: 1px solid #22d3ee; }
#heroBox { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #082f49, stop:0.45 #1e1b4b, stop:1 #4a044e); border-radius: 24px; border: 1px solid #155e75; }
#heroTitle { font-size: 42px; font-weight: 900; color: #ffffff; }
#heroTag { font-size: 16px; color: #a5f3fc; font-weight: 600; }
#heroEn { font-size: 12px; font-weight: 800; color: #f0abfc; letter-spacing: 3px; }
QLabel#chip { background: rgba(8,47,73,0.85); border: 1px solid #0e7490; border-radius: 12px; padding: 6px 12px; font-weight: 700; color: #cffafe; font-size: 13px; }
QPushButton#primaryBtn {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0891b2,stop:1 #2563eb);
    color: white; font-size: 17px; font-weight: 900; border-radius: 14px; padding: 13px 26px; border: 1px solid #22d3ee;
}
QPushButton#primaryBtn:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #06b6d4,stop:1 #3b82f6); }
QPushButton#ghostBtn {
    background: #0d1b33; color: #e2e8f0; font-size: 15px; font-weight: 800; border-radius: 14px;
    padding: 12px 22px; border: 1px solid #1e3a5f;
}
QPushButton#ghostBtn:hover { border: 1px solid #22d3ee; color: #a5f3fc; }
QFrame#worldCard { background: #0d1830; border: 1px solid #1e3a5f; border-radius: 18px; }
QFrame#worldCard:hover { border: 1px solid #22d3ee; }
QLabel#worldTitle { font-size: 19px; font-weight: 900; color: #ffffff; }
QLabel#worldSub { font-size: 11px; font-weight: 700; color: #7dd3fc; letter-spacing: 1px; }
QLabel#worldDesc { font-size: 12.5px; color: #94a3b8; }
QLabel#bossLine { font-size: 13px; font-weight: 800; color: #fda4af; }
QPushButton#stageBtn {
    background: #12233f; border: 1px solid #1e3a5f; border-radius: 10px; padding: 8px 6px;
    font-size: 12.5px; font-weight: 800; color: #e2e8f0;
}
QPushButton#stageBtn:hover { background: #164e7e; border: 1px solid #38bdf8; color: #ffffff; }
QFrame#toolBar { background: #0a1428; border-bottom: 1px solid #1e3a5f; }
QPushButton#toolBtn { background: #12233f; border: 1px solid #1e3a5f; border-radius: 10px; padding: 7px 13px; font-weight: 800; font-size: 13px; color: #e2e8f0; }
QPushButton#toolBtn:hover { border: 1px solid #22d3ee; color: #a5f3fc; }
QFrame#aboutCard { background: #0d1830; border: 1px solid #1e3a5f; border-radius: 18px; }
QLabel#aboutName { font-size: 24px; font-weight: 900; color: #ffffff; }
QLabel#aboutNameEn { font-size: 14px; font-weight: 700; color: #7dd3fc; }
QLabel#kvK { font-size: 13px; font-weight: 800; color: #94a3b8; }
QLabel#kvV { font-size: 13px; font-weight: 800; color: #e2e8f0; }
QPushButton#contactBtn { border-radius: 14px; padding: 12px 18px; font-size: 15px; font-weight: 900; color: white; border: 1px solid rgba(255,255,255,0.25); }
QPushButton#contactBtn:hover { border: 1px solid #ffffff; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: #0a1428; width: 10px; border-radius: 5px; }
QScrollBar::handle:vertical { background: #1e3a5f; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #0e7490; }
QScrollBar:horizontal { background: #0a1428; height: 10px; border-radius: 5px; }
QScrollBar::handle:horizontal { background: #1e3a5f; border-radius: 5px; min-width: 30px; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("NeonHeroesSaga", "Launcher")
        self.setWindowTitle(f"{APP_NAME_AR} — {APP_NAME_EN}")
        # luxury app icon (rendered svg if available)
        ico = svg_icon("logo.svg", 64)
        if not ico.isNull():
            self.setWindowIcon(ico)

        central = QWidget(objectName="central")
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------------------------------------------------------- sidebar
        side = QWidget(objectName="sidebar")
        side.setFixedWidth(260)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(18, 22, 18, 18)
        sl.setSpacing(10)

        logo = QLabel()
        logo.setPixmap(svg_icon("logo.svg", 72).pixmap(72, 72))
        logo.setAlignment(Qt.AlignCenter)
        sl.addWidget(logo)
        t_ar = QLabel(APP_NAME_AR, objectName="appTitleAr")
        t_ar.setAlignment(Qt.AlignCenter)
        sl.addWidget(t_ar)
        t_en = QLabel(APP_NAME_EN, objectName="appTitleEn")
        t_en.setAlignment(Qt.AlignCenter)
        sl.addWidget(t_en)
        sl.addSpacing(14)

        self.nav_btns = {}
        for key, label, icon in [
            ("home", "الرئيسية", "home.svg"),
            ("worlds", "عوالم اللعبة", "globe.svg"),
            ("about", "عن التطبيق", "info.svg"),
        ]:
            b = QPushButton(label)
            b.setObjectName("navBtn")
            b.setIcon(svg_icon(icon, 22))
            b.setIconSize(QSize(22, 22))
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            sl.addWidget(b)
            self.nav_btns[key] = b
        sl.addStretch(1)
        stamp_lbl = QLabel(f"البصمة: {build_stamp()}", objectName="kvK")
        stamp_lbl.setWordWrap(True)
        sl.addWidget(stamp_lbl)
        ver_lbl = QLabel(f"{APP_NAME_EN} v{APP_VERSION} • {GAME_VERSION}")
        ver_lbl.setObjectName("kvK")
        ver_lbl.setWordWrap(True)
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
        self._init_web()

        self.show_page("home")
        self.resize(1280, 800)
        last = int(self.settings.value("lastLevel", 1) or 1)
        self.continue_btn.setText(f"متابعة اللعب  ({stage_code(last)})")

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
        # keep console visible in terminal for debugging (PySide6 6.12: assign as method)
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
        # mini cards on home keep simple labels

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
        hl.setContentsMargins(30, 26, 30, 26)
        hl.setSpacing(8)
        h_en = QLabel(APP_NAME_EN, objectName="heroEn")
        hl.addWidget(h_en)
        h_t = QLabel(APP_NAME_AR, objectName="heroTitle")
        shadow = QGraphicsDropShadowEffect(hl)
        shadow.setBlurRadius(18)
        shadow.setColor(QColor("#22d3ee"))
        shadow.setOffset(0, 0)
        h_t.setGraphicsEffect(shadow)
        hl.addWidget(h_t)
        tag = QLabel("انطلق في ملحمة عبر 8 عوالم و32 مرحلة — اقهر الزعماء، اجمع الشظايا، وحرّر العوالم من الأزمة.", objectName="heroTag")
        tag.setWordWrap(True)
        hl.addWidget(tag)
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
        self.continue_btn.setIcon(svg_icon("play.svg", 22))
        self.continue_btn.setIconSize(QSize(22, 22))
        self.continue_btn.clicked.connect(
            lambda: self.launch_level(int(self.settings.value("lastLevel", 1) or 1)))
        btns.addWidget(self.continue_btn)
        wb = QPushButton("عوالم اللعبة")
        wb.setObjectName("ghostBtn")
        wb.setIcon(svg_icon("globe.svg", 20))
        wb.clicked.connect(lambda: self.show_page("worlds"))
        btns.addWidget(wb)
        btns.addStretch(1)
        hl.addLayout(btns)
        lay.addWidget(hero)

        sec = QLabel("عوالم اللعبة — اختر عالمًا للبدء", objectName="worldTitle")
        lay.addWidget(sec)
        strip_scroll = QScrollArea()
        strip_scroll.setWidgetResizable(True)
        strip_scroll.setFixedHeight(168)
        strip = QWidget(objectName="pageInner")
        srow = QHBoxLayout(strip)
        srow.setContentsMargins(2, 6, 2, 6)
        srow.setSpacing(14)
        for wi, w in enumerate(WORLDS):
            card = QPushButton()
            card.setObjectName("ghostBtn")
            card.setFixedSize(210, 138)
            card.setText(f"{w['code']} • {w['ar']}\n{w['en']}\nالزعيم: {w['boss_ar']}")
            card.setStyleSheet(f"text-align:center; font-size:14px; border-top: 5px solid {w['col']};")
            card.clicked.connect(lambda _=False, i=wi: self.show_page("worlds"))
            srow.addWidget(card)
        srow.addStretch(1)
        strip_scroll.setWidget(strip)
        lay.addWidget(strip_scroll)

        fp = QFrame(objectName="aboutCard")
        fl = QVBoxLayout(fp)
        fl.setContentsMargins(22, 16, 22, 16)
        fl.addWidget(QLabel("بصمة البناء والتحديث", objectName="worldTitle"))
        fl.addWidget(QLabel(
            f"البصمة الحالية: {build_stamp()}  •  إصدار اللانشر v{APP_VERSION}  •  إصدار اللعبة {GAME_VERSION}\n"
            "قاعدة التحديث: أي تحديث عادي يصدر كبناء جديد (بصمة جديدة) لنفس البرنامج، "
            "والتحديث الجوهري (تغيير الرقم الرئيسي) يصدر كبرنامج جديد مستقل باسمه وبصمته الخاصة.",
            objectName="worldDesc"))
        lay.addWidget(fp)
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
        title = QLabel("عوالم اللعبة", objectName="heroTitle")
        title.setStyleSheet("font-size:32px;")
        lay.addWidget(title)
        sub = QLabel("اختر مرحلة وابدأ اللعب فورًا — نجومك تُحدَّث تلقائيًا من حفظ اللعبة.", objectName="worldDesc")
        lay.addWidget(sub)

        self.stage_btns = {}
        grid = QGridLayout()
        grid.setSpacing(18)
        for wi, w in enumerate(WORLDS):
            card = QFrame(objectName="worldCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(18, 16, 18, 16)
            cl.setSpacing(6)
            bar = QFrame()
            bar.setFixedHeight(6)
            bar.setStyleSheet(f"background:{w['col']}; border-radius:3px;")
            cl.addWidget(bar)
            row = QHBoxLayout()
            num = QLabel(w["code"], objectName="worldTitle")
            num.setStyleSheet(f"color:{w['col']}; font-size:30px;")
            row.addWidget(num)
            tt = QVBoxLayout()
            tt.addWidget(QLabel(w["ar"], objectName="worldTitle"))
            tt.addWidget(QLabel(w["en"], objectName="worldSub"))
            row.addLayout(tt)
            row.addStretch(1)
            cl.addLayout(row)
            cl.addWidget(QLabel(w["desc"], objectName="worldDesc"))
            cl.addWidget(QLabel(f"الزعيم الأخير: {w['boss_ar']}  •  صحة {w['hp']} HP", objectName="bossLine"))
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
            cl.addLayout(srow)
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
        back.setIcon(svg_icon("back.svg", 18))
        back.clicked.connect(lambda: self.show_page("home"))
        bl.addWidget(back)
        title = QLabel("اللعبة", objectName="aboutNameEn")
        title.setStyleSheet("font-size:15px;")
        bl.addWidget(title)
        bl.addStretch(1)
        rel = QPushButton("إعادة تحميل")
        rel.setObjectName("toolBtn")
        rel.setIcon(svg_icon("reload.svg", 18))
        rel.clicked.connect(lambda: self.game_view.reload())
        bl.addWidget(rel)
        full = QPushButton("ملء الشاشة")
        full.setObjectName("toolBtn")
        full.setIcon(svg_icon("expand.svg", 18))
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
        lay.addWidget(QLabel("عن التطبيق", objectName="heroTitle"))
        # fix title size for about (reuse style)
        lay.itemAt(lay.count() - 1).widget().setStyleSheet("font-size:32px; font-weight:900; color:#ffffff;")

        dev = QFrame(objectName="aboutCard")
        dl = QVBoxLayout(dev)
        dl.setContentsMargins(24, 20, 24, 20)
        dl.addWidget(QLabel("المطور", objectName="worldSub"))
        dl.addWidget(QLabel("أحمد كمال الجندي", objectName="aboutName"))
        dl.addWidget(QLabel("Ahmed Kamal ElGendy", objectName="aboutNameEn"))
        dl.addWidget(QLabel("مصمم ومطوّر لعبة «ملحمة أبطال النيون» — برمجة وتصميم وتجربة لعب.", objectName="worldDesc"))
        lay.addWidget(dev)

        contact = QFrame(objectName="aboutCard")
        cl2 = QVBoxLayout(contact)
        cl2.setContentsMargins(24, 20, 24, 20)
        cl2.addWidget(QLabel("اتصل بنا", objectName="worldTitle"))
        crow = QHBoxLayout()
        crow.setSpacing(14)
        fb = QPushButton("فيسبوك — Facebook")
        fb.setObjectName("contactBtn")
        fb.setIcon(svg_icon("facebook.svg", 26))
        fb.setIconSize(QSize(26, 26))
        fb.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1877f2,stop:1 #0d5bd7);")
        fb.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(FB_URL)))
        crow.addWidget(fb)
        tg = QPushButton("تليجرام — Telegram")
        tg.setObjectName("contactBtn")
        tg.setIcon(svg_icon("telegram.svg", 26))
        tg.setIconSize(QSize(26, 26))
        tg.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #229ed9,stop:1 #1479b8);")
        tg.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(TG_URL)))
        crow.addWidget(tg)
        crow.addStretch(1)
        cl2.addLayout(crow)
        cl2.addWidget(QLabel("تابعنا على فيسبوك وتيليجرام لآخر التحديثات والأخبار.", objectName="worldDesc"))
        lay.addWidget(contact)

        ver = QFrame(objectName="aboutCard")
        vl = QVBoxLayout(ver)
        vl.setContentsMargins(24, 20, 24, 20)
        vl.addWidget(QLabel("الإصدار وبصمة البناء", objectName="worldTitle"))
        for k, v in [
            ("اسم اللعبة", f"{APP_NAME_AR}  ({APP_NAME_EN})"),
            ("إصدار اللانشر", APP_VERSION),
            ("إصدار اللعبة المدمجة", GAME_VERSION),
            ("بصمة البناء", build_stamp()),
            ("التقنية", "PySide6 (Qt) — Python"),
            ("المنصة", "Windows"),
        ]:
            r = QHBoxLayout()
            r.addWidget(QLabel(k, objectName="kvK"))
            r.addWidget(QLabel(v, objectName="kvV"))
            r.addStretch(1)
            vl.addLayout(r)
        lay.addWidget(ver)

        pol = QFrame(objectName="aboutCard")
        pl = QVBoxLayout(pol)
        pl.setContentsMargins(24, 20, 24, 20)
        pl.addWidget(QLabel("سياسة التحديث", objectName="worldTitle"))
        pl.addWidget(QLabel(
            "• تحديثات عادية: تُبنى كبناء جديد برقم بصمة محدَّث لنفس البرنامج.\n"
            "• تحديث جوهري (تغيير الرقم الرئيسي للإصدار): يُبنى كبرنامج جديد مستقل ببصمة واسمه الخاص، "
            "ويُثبَّت بجانب الإصدار السابق دون حذفه.\n"
            "• كل بناء يحمل بصمته داخل صفحة «عن التطبيق» والصفحة الرئيسية للتتبع والتحقق.",
            objectName="worldDesc"))
        lay.addWidget(pol)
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
    try:
        app.setLayoutDirection(Qt.RightToLeft)
    except Exception:
        pass
    app.setStyleSheet(STYLES)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
