#!/usr/bin/env bash
# ============================================================
#  Anwesenheit-MK1 Offline-Build-Kit v1.0.1
#  Schritt 4 - Mac-App offline bauen (auf dem Mac aus Schritt 1
#  oder einem gleichartigen Mac mit gleicher Python-Version).
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"
KIT="$PWD"
APP="Anwesenheit-MK1"

if [ "$(uname)" != "Darwin" ]; then echo "[FEHLER] Dieses Skript laeuft nur unter macOS."; exit 1; fi
if [ ! -f offline_pakete_mac/python_version.txt ]; then
    echo "[FEHLER] 'offline_pakete_mac' fehlt - zuerst 1_mac_pakete_herunterladen.sh ausfuehren."
    exit 1
fi
if [ ! -f ../app.py ] || [ ! -f "../$APP.spec" ]; then
    echo "[FEHLER] Quellcode fehlt - der Kit-Ordner muss im Projektordner liegen."
    exit 1
fi
PYVER="$(cat offline_pakete_mac/python_version.txt)"
PYTHON=""
for c in "python$PYVER" python3 python \
         "/Library/Frameworks/Python.framework/Versions/$PYVER/bin/python3" \
         "/opt/homebrew/bin/python$PYVER" "/usr/local/bin/python$PYVER"; do
    if command -v "$c" >/dev/null 2>&1 &&
       "$c" -c "import sys;sys.exit(0 if '%d.%d'%sys.version_info[:2]=='$PYVER' else 1)"; then
        PYTHON="$c"; break
    fi
done
if [ -z "$PYTHON" ]; then echo "[FEHLER] Python $PYVER nicht gefunden (bei Anaconda zuerst: conda activate anwesenheit)."; exit 1; fi
if ! "$PYTHON" -c "import tkinter" 2>/dev/null; then
    echo "[FEHLER] Diesem Python fehlt tkinter (python.org-Installer nehmen oder 'brew install python-tk')."
    exit 1
fi

( cd offline_pakete_mac && shasum -a 256 -c SHA256SUMS.txt )
rm -rf venv_mac build_tmp
"$PYTHON" -m venv venv_mac
venv_mac/bin/python -m pip install --no-index --find-links offline_pakete_mac -r paketliste_mac.txt --disable-pip-version-check

VER="$(sed -nE 's/^APP_VERSION = "(.*)"/\1/p' ../anwesenheit/__init__.py)"
( cd .. && "$KIT/venv_mac/bin/python" -m unittest discover -s tests )
( cd .. && "$KIT/venv_mac/bin/pyinstaller" --noconfirm --clean \
    --distpath "$KIT/build_tmp/dist" --workpath "$KIT/build_tmp/work" "$APP.spec" )
"build_tmp/dist/$APP.app/Contents/MacOS/$APP" --selbsttest

mkdir -p fertige_app
rm -rf "fertige_app/$APP.app"
ditto "build_tmp/dist/$APP.app" "fertige_app/$APP.app"
ditto -c -k --keepParent "fertige_app/$APP.app" "fertige_app/$APP-v$VER-macos-$(uname -m).zip"
rm -rf build_tmp

echo
echo "FERTIG: $KIT/fertige_app"
ls -1 fertige_app
