# -*- mode: python ; coding: utf-8 -*-
# نسخة بورتابل بملف EXE واحد (OneFile) للويندوز.
datas = [
    ('www/index.html', 'www'),
    ('assets/logo.svg', 'assets'), ('assets/home.svg', 'assets'),
    ('assets/globe.svg', 'assets'), ('assets/info.svg', 'assets'),
    ('assets/play.svg', 'assets'), ('assets/back.svg', 'assets'),
    ('assets/reload.svg', 'assets'), ('assets/expand.svg', 'assets'),
    ('assets/facebook.svg', 'assets'), ('assets/telegram.svg', 'assets'),
    ('assets/sun.svg', 'assets'), ('assets/moon.svg', 'assets'),
    ('assets/update.svg', 'assets'),
    ('assets/fonts', 'assets/fonts'),
    ('assets/worlds', 'assets/worlds'),
    ('VERSION', '.'),
]
from PyInstaller.utils.hooks import collect_data_files
datas += collect_data_files('certifi')
hiddenimports = [
    'PySide6.QtWebEngineWidgets',
    'PySide6.QtWebEngineCore',
    'PySide6.QtSvg',
    'PySide6.QtNetwork',
    'certifi',
]
a = Analysis(['main.py'], pathex=[], binaries=[], datas=datas, hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False, optimize=0)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='NeonHeroesSaga',
    debug=False, bootloader_ignore_signals=False, strip=False, upx=True,
    console=False, disable_windowed_traceback=False, argv_emulation=False,
    target_arch=None, codesign_identity=None, entitlements_file=None, icon='assets/app.ico')
