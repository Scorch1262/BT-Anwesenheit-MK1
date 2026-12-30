"""Konfiguration (eine JSON-Datei im Benutzerordner)."""

import copy
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import sys
import threading
import uuid

from . import ALTER_NAME, APP_NAME

ARTEN = {
    "klassisch": "Bluetooth-Adresse (iPhone, iPad, Watch, Android)",
    "ble_adresse": "BLE-Adresse (Tracker, Fitness-Band, Tag)",
    "ble_name": "BLE-Gerätename (enthält)",
    "ibeacon": "iBeacon-UUID",
}

STANDARD = {
    "mqtt": {"aktiv": False, "host": "", "port": 1883, "benutzer": "", "passwort": "",
             "basis_topic": "anwesenheit", "client_id": "anwesenheit-mk1", "retain": False},
    "web": {"port": 8120, "kennwort_hash": "", "kennwort_gefragt": False},
    "abwesend_nach_s": 180,
    "abfrage_alle_s": 20,
    "personen": [],
}


def datenordner(name=APP_NAME):
    if sys.platform == "win32":
        basis = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        basis = os.path.expanduser("~/Library/Application Support")
    else:
        basis = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(basis, name)


def uebernehmen(neu, alt):
    """Kopiert die Daten aus der Zeit vor der Umbenennung (das Original bleibt liegen)."""
    if not os.path.exists(neu) and os.path.isfile(alt):
        os.makedirs(os.path.dirname(neu), exist_ok=True)
        shutil.copyfile(alt, neu)


def slug(name):
    s = name.strip().lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9_-]+", "_", s).strip("_")


def mac_normal(text):
    """'aa-bb-cc-dd-ee-ff' -> 'AA:BB:CC:DD:EE:FF', sonst None."""
    h = re.sub(r"[\s:.-]", "", text or "")
    if not re.fullmatch(r"[0-9a-fA-F]{12}", h):
        return None
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)).upper()


def wert_normal(art, wert):
    """Prüft die Kennung eines Geräts und bringt sie in eine einheitliche Form."""
    wert = (wert or "").strip()
    if art == "klassisch":
        mac = mac_normal(wert)
        if not mac:
            raise ValueError("Bluetooth-Adresse bitte als AA:BB:CC:DD:EE:FF eingeben.")
        return mac
    if art == "ble_adresse":
        mac = mac_normal(wert)
        if mac:
            return mac
        try:  # macOS zeigt statt der Adresse eine UUID
            return str(uuid.UUID(wert)).upper()
        except ValueError:
            raise ValueError("BLE-Adresse bitte als AA:BB:CC:DD:EE:FF (Mac: UUID) eingeben.")
    if art == "ibeacon":
        try:
            return str(uuid.UUID(wert)).upper()
        except ValueError:
            raise ValueError("Die iBeacon-UUID ist ungültig.")
    if art == "ble_name":
        if len(wert) < 3:
            raise ValueError("Der Gerätename braucht mindestens 3 Zeichen.")
        return wert
    raise ValueError("Unbekannte Geräteart.")


def hashen(kennwort, salz=None):
    salz = salz or secrets.token_bytes(16)
    wert = hashlib.pbkdf2_hmac("sha256", kennwort.encode("utf-8"), salz, 200_000)
    return f"{salz.hex()}${wert.hex()}"


def kennwort_passt(kennwort, gespeichert):
    try:
        salz = bytes.fromhex(gespeichert.split("$")[0])
    except ValueError:
        return False
    return hmac.compare_digest(hashen(kennwort, salz), gespeichert)


class Konfig:
    def __init__(self, pfad=None):
        self.pfad = pfad or os.path.join(datenordner(), "config.json")
        self.lock = threading.RLock()
        self.daten = copy.deepcopy(STANDARD)
        self.fehler = ""
        if not pfad:
            try:
                uebernehmen(self.pfad, os.path.join(datenordner(ALTER_NAME), "config.json"))
            except OSError as e:
                self.fehler = f"Alte Daten nicht übernommen: {e}"
        try:
            with open(self.pfad, encoding="utf-8") as f:
                geladen = json.load(f)
            for k, v in geladen.items():
                if k in ("mqtt", "web"):
                    self.daten[k].update(v)
                elif k in self.daten:
                    self.daten[k] = v
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as e:
            self.fehler = f"Konfiguration nicht lesbar: {e}"
            try:
                os.replace(self.pfad, self.pfad + ".defekt")
            except OSError:
                pass

        # Bis 2.1.0 wurde ein Passwort automatisch erzeugt; es wird nicht übernommen.
        self.daten["web"].pop("passwort", None)

    def kennwort_setzen(self, kennwort):
        """Leeres Kennwort = Zugriff aus dem Netzwerk ohne Anmeldung."""
        if kennwort and len(kennwort) < 8:
            raise ValueError("Das Kennwort braucht mindestens 8 Zeichen.")
        with self.lock:
            self.daten["web"]["kennwort_hash"] = hashen(kennwort) if kennwort else ""
            self.daten["web"]["kennwort_gefragt"] = True
            self.speichern()

    def get(self):
        with self.lock:
            return copy.deepcopy(self.daten)

    def speichern(self):
        with self.lock:
            os.makedirs(os.path.dirname(self.pfad) or ".", exist_ok=True)
            tmp = self.pfad + ".neu"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.daten, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.pfad)

    def person_neu(self, name):
        name = name.strip()
        s = slug(name)
        if not s or s in ("status", "jemand"):
            raise ValueError("Bitte einen anderen Namen wählen.")
        with self.lock:
            if any(slug(p["name"]) == s for p in self.daten["personen"]):
                raise ValueError("Diese Person gibt es schon.")
            p = {"id": uuid.uuid4().hex[:8], "name": name, "geraete": []}
            self.daten["personen"].append(p)
            self.speichern()
            return p["id"]

    def person_weg(self, pid):
        with self.lock:
            self.daten["personen"] = [p for p in self.daten["personen"] if p["id"] != pid]
            self.speichern()

    def geraet_neu(self, pid, bezeichnung, art, wert, min_rssi=-100):
        wert = wert_normal(art, wert)
        with self.lock:
            for p in self.daten["personen"]:
                if p["id"] == pid:
                    g = {"id": uuid.uuid4().hex[:8], "bezeichnung": bezeichnung.strip() or "Gerät",
                         "art": art, "wert": wert, "min_rssi": int(min_rssi)}
                    p["geraete"].append(g)
                    self.speichern()
                    return g["id"]
        raise ValueError("Person nicht gefunden.")

    def geraet_weg(self, gid):
        with self.lock:
            for p in self.daten["personen"]:
                p["geraete"] = [g for g in p["geraete"] if g["id"] != gid]
            self.speichern()
