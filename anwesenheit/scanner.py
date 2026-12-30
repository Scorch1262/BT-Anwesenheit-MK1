"""Bluetooth: BLE-Werbepakete (bleak) und gezielte Abfrage eingetragener Adressen.

Es wird nie gekoppelt.
"""

import asyncio
import errno
import socket
import sys
import threading
import time
import uuid

NEUSTART_S = 60


def ibeacon_uuid(hersteller):
    d = (hersteller or {}).get(0x004C)
    if d and len(d) >= 23 and d[0] == 0x02 and d[1] == 0x15:
        return str(uuid.UUID(bytes=bytes(d[2:18]))).upper()
    return None


class BleScanner(threading.Thread):
    def __init__(self, engine):
        super().__init__(daemon=True, name="BLE")
        self.engine = engine
        self.ende = threading.Event()
        self.anlernen_bis = 0
        self.nah = {}   # nur während "Anlernen", nur im Speicher
        self.nah_min_rssi = -55

    def anlernen(self, sekunden=20):
        self.nah = {}
        self.anlernen_bis = time.time() + sekunden

    def _paket(self, geraet, adv):
        name = adv.local_name or geraet.name or ""
        beacon = ibeacon_uuid(adv.manufacturer_data)
        if time.time() < self.anlernen_bis:
            if adv.rssi >= self.nah_min_rssi:
                self.nah[geraet.address.upper()] = (name, adv.rssi, beacon)
        self.engine.ble_paket(geraet.address, name, adv.rssi, beacon)

    async def _lauf(self):
        from bleak import BleakScanner
        while not self.ende.is_set():
            try:
                async with BleakScanner(detection_callback=self._paket):
                    self.engine.gesund("ble")
                    ab = time.time()
                    while not self.ende.is_set() and time.time() - ab < NEUSTART_S:
                        await asyncio.sleep(0.5)
            except Exception as e:  # je nach System sehr verschiedene Fehlerarten
                self.engine.gestoert("ble", str(e) or e.__class__.__name__)
                for _ in range(20):
                    if self.ende.is_set():
                        return
                    await asyncio.sleep(0.5)

    def run(self):
        try:
            asyncio.run(self._lauf())
        except Exception as e:
            self.engine.gestoert("ble", str(e) or e.__class__.__name__)


# ---- Gezielte Abfrage (klassisches Bluetooth) ---------------------------
# Windows und Linux: Verbindungsversuch auf einen unbenutzten RFCOMM-Kanal. Antwortet das
# Gerät (auch mit Ablehnung), ist es in Reichweite.
DA_CODES = {10061, 10013, errno.ECONNREFUSED, errno.EACCES}
WEG_CODES = {10060, 10064, 10065, 10051, errno.ETIMEDOUT, errno.EHOSTDOWN, errno.EHOSTUNREACH}
KANAL = 30


def code_bewerten(code):
    if code == 0 or code in DA_CODES:
        return True
    if code in WEG_CODES:
        return False
    return None


def abfragen(mac):
    """-> (True = da / False = nicht da / None = Fehler, Erklärung)"""
    if sys.platform == "darwin":
        try:
            from IOBluetooth import IOBluetoothDevice
            d = IOBluetoothDevice.deviceWithAddressString_(mac.replace(":", "-"))
            if d is None:
                return None, "Adresse wird von macOS nicht angenommen"
            r = d.remoteNameRequest_(None)
            return r == 0, f"Namensabfrage, Ergebnis {r}"
        except Exception as e:
            return None, str(e) or e.__class__.__name__
    if not hasattr(socket, "AF_BLUETOOTH"):
        return None, "Dieses System bietet keine Bluetooth-Sockets"
    try:
        s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
    except OSError as e:
        return None, f"Kein Bluetooth verfügbar: {e}"
    try:
        s.connect((mac, KANAL))
        return True, "Gerät hat geantwortet"
    except socket.timeout:
        return False, "keine Antwort"
    except OSError as e:
        code = getattr(e, "winerror", None) or e.errno
        # Linux meldet so einen fehlenden oder ausgeschalteten Adapter (kein "nicht da").
        if sys.platform.startswith("linux") and code == errno.EHOSTUNREACH:
            return None, "Bluetooth-Adapter fehlt oder ist aus"
        return code_bewerten(code), f"Fehlercode {code}"
    finally:
        s.close()


class Abfrager(threading.Thread):
    def __init__(self, engine, funktion=abfragen):
        super().__init__(daemon=True, name="Abfrage")
        self.engine = engine
        self.funktion = funktion
        self.ende = threading.Event()

    def runde(self):
        for p in self.engine.konfig.get()["personen"]:
            for g in p["geraete"]:
                if g["art"] != "klassisch" or self.ende.is_set():
                    continue
                ok, info = self.funktion(g["wert"])
                if ok is None:
                    self.engine.gestoert("klassisch", info)
                    continue
                self.engine.gesund("klassisch")
                if ok:
                    self.engine.erreichbar(g["id"])

    def run(self):
        while not self.ende.is_set():
            self.runde()
            self.ende.wait(self.engine.konfig.get()["abfrage_alle_s"])
