"""Entscheidet aus den Sichtungen, wer anwesend ist.

1 = mindestens ein Gerät wurde innerhalb der Abwesenheitszeit erkannt
0 = seit mindestens dieser Zeit erfolgreich gesucht und nichts gefunden
None = unbekannt (gerade gestartet oder Bluetooth gestört) -> wird nicht gesendet
"""

import threading
import time
from collections import deque

from .konfig import slug

LUECKE_S = 30  # längere Pause = Ruhezustand des Rechners


def methode(art):
    return "klassisch" if art == "klassisch" else "ble"


def passt(g, adresse, name, ibeacon):
    art, wert = g["art"], g["wert"]
    if art == "ble_adresse":
        return (adresse or "").upper() == wert
    if art == "ble_name":
        return bool(name) and wert.casefold() in name.casefold()
    if art == "ibeacon":
        return ibeacon == wert
    return False


class Engine:
    def __init__(self, konfig, uhr=time.time):
        self.konfig = konfig
        self.uhr = uhr
        self.lock = threading.RLock()
        self.gesehen = {}      # geraet_id -> (zeit, rssi)
        self.neu_seit = {}     # geraet_id -> ab wann gesucht
        self.gesund_seit = {"ble": None, "klassisch": None}
        self.stoerung = {"ble": "", "klassisch": ""}
        self.zustand = {}      # person_id -> 0/1/None
        self.ereignisse = deque(maxlen=300)
        self._letzter_takt = uhr()

    def log(self, text):
        with self.lock:
            self.ereignisse.append(time.strftime("%d.%m. %H:%M:%S  ") + text)

    # ---- Meldungen der Scanner --------------------------------------
    def gesund(self, m):
        with self.lock:
            if self.gesund_seit[m] is None:
                self.gesund_seit[m] = self.uhr()
            self.stoerung[m] = ""

    def gestoert(self, m, text):
        with self.lock:
            if self.stoerung[m] != text:
                self.log(f"Bluetooth ({'BLE' if m == 'ble' else 'Abfrage'}): {text}")
            self.stoerung[m] = text
            self.gesund_seit[m] = None

    def ble_paket(self, adresse, name, rssi, ibeacon=None):
        """Nur eingetragene Geräte werden gemerkt, alles andere wird sofort verworfen."""
        for p in self.konfig.get()["personen"]:
            for g in p["geraete"]:
                if passt(g, adresse, name, ibeacon) and rssi >= g.get("min_rssi", -100):
                    with self.lock:
                        self.gesehen[g["id"]] = (self.uhr(), rssi)

    def erreichbar(self, gid):
        with self.lock:
            self.gesehen[gid] = (self.uhr(), None)

    # ---- Auswertung ---------------------------------------------------
    def takt(self):
        cfg = self.konfig.get()
        jetzt = self.uhr()
        grenze = cfg["abwesend_nach_s"]
        with self.lock:
            if jetzt - self._letzter_takt > LUECKE_S:
                for m in self.gesund_seit:
                    self.gesund_seit[m] = None
            self._letzter_takt = jetzt
            neu = {}
            for p in cfg["personen"]:
                da = False
                sicher = bool(p["geraete"])
                for g in p["geraete"]:
                    start = self.neu_seit.setdefault(g["id"], jetzt)
                    s = self.gesehen.get(g["id"])
                    if s and jetzt - s[0] <= grenze:
                        da = True
                    seit = self.gesund_seit[methode(g["art"])]
                    if seit is None or jetzt - max(seit, start) < grenze:
                        sicher = False
                alt = self.zustand.get(p["id"])
                z = 1 if da else 0 if sicher else alt if alt == 0 else None
                if z != alt and z is not None:
                    self.log(f"{p['name']}: {'anwesend' if z else 'abwesend'}")
                neu[p["id"]] = z
            self.zustand = neu

    def mqtt_werte(self):
        cfg = self.konfig.get()
        with self.lock:
            werte = {}
            alle = []
            for p in cfg["personen"]:
                z = self.zustand.get(p["id"])
                alle.append(z)
                if z is not None:
                    werte[slug(p["name"])] = z
            if 1 in alle:
                werte["jemand"] = 1
            elif alle and all(z == 0 for z in alle):
                werte["jemand"] = 0
            return werte
