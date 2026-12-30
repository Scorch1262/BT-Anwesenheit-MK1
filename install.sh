#!/usr/bin/env bash
# BT-Anwesenheit MK1 – Installation unter Linux (Raspberry Pi OS, Debian, Ubuntu)
#   sudo ./install.sh                      installieren oder aktualisieren
#   sudo ./install.sh --kennwort-loeschen  vergessenes Kennwort entfernen
#   sudo ./install.sh --entfernen          Dienst und Programm entfernen (Daten bleiben)
set -euo pipefail

ZIEL=/opt/bt-anwesenheit
DATEN=/var/lib/bt-anwesenheit
NUTZER=btanwesenheit
DIENST=bt-anwesenheit
EINHEIT=/etc/systemd/system/$DIENST.service
QUELLE="$(cd "$(dirname "$0")" && pwd)"
# Python des Systems (nur dieses hat sicher Bluetooth-Unterstützung)
PY=/usr/bin/python3

[ "$(id -u)" = 0 ] || { echo "[FEHLER] Bitte mit sudo starten."; exit 1; }
command -v systemctl >/dev/null || { echo "[FEHLER] Dieses Skript braucht systemd."; exit 1; }

als_nutzer() { runuser -u "$NUTZER" -- env XDG_CONFIG_HOME="$DATEN" "$@"; }

case "${1:-}" in
  --entfernen)
    systemctl disable --now "$DIENST" 2>/dev/null || true
    rm -f "$EINHEIT"; rm -rf "$ZIEL"; systemctl daemon-reload
    echo "Entfernt. Die Daten liegen noch in $DATEN."
    exit 0 ;;
  --kennwort-loeschen)
    systemctl stop "$DIENST"
    als_nutzer "$ZIEL/venv/bin/python" "$ZIEL/app.py" --kennwort-loeschen
    systemctl start "$DIENST"
    exit 0 ;;
  "") ;;
  *) echo "Unbekannte Option: $1"; exit 1 ;;
esac

if command -v apt-get >/dev/null; then
    echo "== Systempakete =="
    apt-get update -qq || echo "[HINWEIS] Paketlisten nicht aktualisiert."
    apt-get install -y -qq bluez python3 python3-venv
fi
"$PY" -c 'import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)' || {
    echo "[FEHLER] Python 3.10 oder neuer noetig (vorhanden: $("$PY" --version))."; exit 1; }
"$PY" -c 'import socket,sys;sys.exit(0 if hasattr(socket,"AF_BLUETOOTH") else 1)' ||
    echo "[HINWEIS] Dieses Python kann keine Adressen abfragen (iPhone/Watch werden nicht erkannt)."

id "$NUTZER" >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin "$NUTZER"
getent group bluetooth >/dev/null || groupadd --system bluetooth
usermod -aG bluetooth "$NUTZER"

echo "== Programm nach $ZIEL =="
systemctl stop "$DIENST" 2>/dev/null || true
mkdir -p "$ZIEL" "$DATEN"
rm -rf "$ZIEL/anwesenheit"
cp -r "$QUELLE/anwesenheit" "$QUELLE/app.py" "$QUELLE/icon.png" "$ZIEL/"
find "$ZIEL/anwesenheit" -name __pycache__ -exec rm -rf {} +
chown -R "$NUTZER" "$DATEN"
chmod 700 "$DATEN"
chmod -R a+rX "$ZIEL"

[ -x "$ZIEL/venv/bin/python" ] || "$PY" -m venv "$ZIEL/venv"
"$ZIEL/venv/bin/python" -m pip install -q "bleak==3.1.0"
chmod -R a+rX "$ZIEL/venv"

cat > "$EINHEIT" <<UNIT
[Unit]
Description=BT-Anwesenheit MK1
After=network-online.target bluetooth.service
Wants=network-online.target bluetooth.service

[Service]
User=$NUTZER
SupplementaryGroups=bluetooth
Environment=XDG_CONFIG_HOME=$DATEN
Environment=PYTHONUNBUFFERED=1
Environment=BTA_DIENST=1
ExecStart=$ZIEL/venv/bin/python $ZIEL/app.py --kein-browser
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now bluetooth 2>/dev/null || echo "[HINWEIS] Bluetooth-Dienst nicht gestartet."
command -v rfkill >/dev/null && rfkill unblock bluetooth || true
systemctl enable --now "$DIENST"

IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo
echo "FERTIG. Webseite: http://${IP:-<IP-dieses-Rechners>}:8120"
echo "Beim ersten Aufruf kann ein Kennwort vergeben werden."
echo "Meldungen ansehen: journalctl -u $DIENST -f"
