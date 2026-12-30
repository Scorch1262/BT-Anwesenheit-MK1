#!/usr/bin/env bash
# ============================================================
#  Anwesenheit-MK1 Offline-Build-Kit v1.0.0
#  Schritt 1 - auf dem Mac (mit Internet) ausfuehren.
#
#  Laedt alle Pakete als fertige Wheels:
#    offline_pakete/      fuer Windows 64-Bit (Schritte 2 und 3)
#    offline_pakete_mac/  fuer diesen Mac     (Schritt 4)
#  Dabei wird nichts installiert.
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

PY_VER="3.11"                 # Python-Version auf dem Windows-PC
PY_TAG="${PY_VER/./}"

echo
echo "=== Anwesenheit-MK1: Schritt 1 - Pakete herunterladen ==="
echo

PYTHON=""
for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -m pip --version >/dev/null 2>&1; then
        PYTHON="$c"; break
    fi
done
if [ -z "$PYTHON" ]; then
    echo "[FEHLER] Kein python3 mit pip gefunden (https://www.python.org)."
    exit 1
fi
echo "Benutze: $("$PYTHON" --version 2>&1)"

pruefsummen() {
    ( cd "$1" && { shasum -a 256 *.whl > SHA256SUMS.txt 2>/dev/null || sha256sum *.whl > SHA256SUMS.txt; } )
}

# --- Windows ------------------------------------------------------
# Die Liste ist vollstaendig ausgeschrieben, weil pip Bedingungen wie
# "nur unter Windows" sonst anhand DIESES Macs auswertet.
cat > paketliste.txt <<'LISTE'
pyinstaller==6.22.3
pyinstaller-hooks-contrib
altgraph
packaging
setuptools
pefile
pywin32-ctypes
bleak==3.1.0
async-timeout
typing-extensions
winrt-runtime
winrt-Windows.Devices.Bluetooth
winrt-Windows.Devices.Bluetooth.Advertisement
winrt-Windows.Devices.Bluetooth.GenericAttributeProfile
winrt-Windows.Devices.Enumeration
winrt-Windows.Devices.Radios
winrt-Windows.Foundation
winrt-Windows.Foundation.Collections
winrt-Windows.Storage.Streams
LISTE

echo
echo "Lade Windows-Pakete (64-Bit, Python ${PY_VER}) ..."
rm -rf offline_pakete
mkdir -p offline_pakete
echo "$PY_VER" > offline_pakete/python_version.txt
"$PYTHON" -m pip download -r paketliste.txt -d offline_pakete --no-deps \
    --platform win_amd64 --python-version "$PY_TAG" --implementation cp --abi "cp$PY_TAG" \
    --only-binary=:all: --disable-pip-version-check
pruefsummen offline_pakete

# --- macOS ----------------------------------------------------------
if [ "$(uname)" = "Darwin" ]; then
    echo
    echo "Lade Mac-Pakete ..."
    printf '%s\n' "pyinstaller==6.22.3" "bleak==3.1.0" "pyobjc-framework-IOBluetooth>=12" > paketliste_mac.txt
    rm -rf offline_pakete_mac
    mkdir -p offline_pakete_mac
    "$PYTHON" -c 'import sys;print("%d.%d" % sys.version_info[:2])' > offline_pakete_mac/python_version.txt
    "$PYTHON" -m pip download -r paketliste_mac.txt -d offline_pakete_mac \
        --only-binary=:all: --disable-pip-version-check
    pruefsummen offline_pakete_mac
fi

echo
echo "============================================================"
echo " FERTIG."
echo " Windows-exe: den kompletten Projektordner auf den Win10-PC"
echo "              kopieren, dort Schritt 2 und 3 starten."
echo " Mac-App:     ./4_mac_app_bauen.sh auf diesem Mac starten."
echo "============================================================"
