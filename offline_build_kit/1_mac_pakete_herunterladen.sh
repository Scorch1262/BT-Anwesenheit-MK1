#!/usr/bin/env bash
# ============================================================
#  Anwesenheit-MK1 Offline-Build-Kit v1.0.1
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

# bleak braucht Python 3.10 oder neuer; auf dem Mac ausserdem tkinter (fuer Schritt 4).
geeignet() {
    "$1" -c 'import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)' >/dev/null 2>&1 &&
    "$1" -m pip --version >/dev/null 2>&1 &&
    { [ "$(uname)" != "Darwin" ] || "$1" -c 'import tkinter' >/dev/null 2>&1; }
}
PYTHON=""
for c in python3 python python3.13 python3.12 python3.11 python3.10 \
         /Library/Frameworks/Python.framework/Versions/3.1*/bin/python3 \
         /opt/homebrew/bin/python3.1[0-9] /usr/local/bin/python3.1[0-9]; do
    if command -v "$c" >/dev/null 2>&1 && geeignet "$c"; then
        PYTHON="$c"; break
    fi
done
if [ -z "$PYTHON" ]; then
    echo "[FEHLER] Kein Python 3.10 oder neuer (mit pip und tkinter) gefunden."
    echo "         Gefunden wurde nur: $(python3 --version 2>&1 || echo nichts)"
    echo
    echo "  Mit Anaconda:"
    echo "     conda create -n anwesenheit python=3.12 -y"
    echo "     conda activate anwesenheit"
    echo "     ./1_mac_pakete_herunterladen.sh"
    echo "  Ohne Anaconda: Installer von https://www.python.org verwenden."
    exit 1
fi
echo "Benutze: $("$PYTHON" --version 2>&1) ($PYTHON)"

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
