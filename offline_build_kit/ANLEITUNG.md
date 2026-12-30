# BT-Anwesenheit-MK1 – offline bauen

**Offline-Build-Kit v2.0.0** (passend zu BT-Anwesenheit-MK1 2.2.0)

Voraussetzungen: auf dem Win10-PC Python 3.11 (64-Bit), auf dem Mac Python 3.10 oder neuer.

## 1. Mac, mit Internet
Anaconda-`(base)` mit Python 3.9 oder älter reicht nicht. Dann vorher:
```bash
conda create -n anwesenheit python=3.12 -y
conda activate anwesenheit
```
(Für Schritt 4 dieselbe Umgebung wieder aktivieren.)

```bash
cd ~/Downloads/BT-Anwesenheit-MK1/offline_build_kit
chmod +x *.sh
./1_mac_pakete_herunterladen.sh
```
Es entstehen `offline_pakete` (Windows) und `offline_pakete_mac` (Mac).

## 2. Win10-PC, ohne Internet
Den **kompletten Projektordner** kopieren (z. B. per USB-Stick) und
`2_win10_pakete_installieren.bat` doppelklicken. Nur einmal nötig.

## 3. Win10-PC
`3_win10_exe_bauen.bat` doppelklicken. Ergebnis in `fertige_exe`.
Liegt im Kit-Ordner genau eine Projekt-ZIP, wird deren Quellcode gebaut.

## 4. Mac-App, ohne Internet
```bash
./4_mac_app_bauen.sh
```
Ergebnis in `fertige_app`, für die Prozessorart dieses Macs (Apple Silicon oder Intel).

## Fehlerbehebung
- **Kein passendes Python 3.11:** Bei anderem Python `PY_VER` in Schritt 1 anpassen und neu laden.
- **DEFEKT / FEHLT:** `offline_pakete` erneut kopieren.
- **Defender meldet die exe:** bei unsignierten PyInstaller-Dateien üblich; Ausnahme eintragen.

Nach einem Versionswechsel von 1.x: Schritt 1 und 2 müssen nicht wiederholt werden, die Pakete sind gleich.
