#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt pyinstaller pillow >/dev/null 2>&1 || true
rm -rf build dist AppDir
python3 -m PyInstaller --noconfirm neonheroes.spec

mkdir -p AppDir/usr/bin AppDir/usr/share/icons/hicolor/256x256/apps AppDir/usr/share/applications
cp -r dist/NeonHeroesSaga/. AppDir/usr/bin/

# icon: render svg -> png via Qt offscreen
python3 - <<'PYEOF'
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap, QPainter
    from PySide6.QtWidgets import QApplication
    _app = QApplication([])
    r = QSvgRenderer("assets/logo.svg")
    pix = QPixmap(256, 256); pix.fill(Qt.transparent)
    p = QPainter(pix); r.render(p); p.end()
    pix.save("AppDir/usr/share/icons/hicolor/256x256/apps/neonheroes-saga.png")
    pix.save("AppDir/neonheroes-saga.png")
    print("icon rendered")
except Exception as e:
    print("icon render failed:", e)
PYEOF
[ -f AppDir/usr/share/icons/hicolor/256x256/apps/neonheroes-saga.png ] || cp assets/logo.svg AppDir/neonheroes-saga.png
ln -sf usr/share/icons/hicolor/256x256/apps/neonheroes-saga.png AppDir/.DirIcon 2>/dev/null || true

cat > AppDir/neonheroes-saga.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Neon Heroes Saga
Name[ar]=ملحمة أبطال النيون
Comment=ملحمة أبطال النيون — لانشر PySide6
Exec=NeonHeroesSaga
Icon=neonheroes-saga
Terminal=false
Categories=Game;
EOF
cp AppDir/neonheroes-saga.desktop AppDir/usr/share/applications/

cat > AppDir/AppRun <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
export PATH="$HERE/usr/bin:$PATH"
exec "$HERE/usr/bin/NeonHeroesSaga" "$@"
EOF
chmod +x AppDir/AppRun AppDir/usr/bin/NeonHeroesSaga

if command -v appimagetool >/dev/null 2>&1; then
  appimagetool AppDir dist/NeonHeroesSaga-x86_64.AppImage
else
  echo "appimagetool not found — AppDir ready at ./AppDir (CI will build the AppImage)."
fi
echo "DONE."
find AppDir -maxdepth 2 | head -30
