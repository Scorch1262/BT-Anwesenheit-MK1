"""Webserver (nur Standardbibliothek).

Zugriff: ohne Kennwort offen im Netzwerk. Ist eines vergeben, gilt es für alle
außer dem Rechner selbst (HTTP-Anmeldung, Benutzername beliebig).
"""

import base64
import ipaddress
import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import APP_VERSION, autostart, mqtt
from .konfig import ARTEN, kennwort_passt, mac_normal
from .scanner import abfragen
from .seite import PAGE

LOKALE_NAMEN = {"localhost", "127.0.0.1", "::1"}


def ist_lokal(adresse, host_kopf):
    """Nur wenn Absender UND aufgerufene Adresse lokal sind (schützt vor DNS-Rebinding)."""
    try:
        name = urlsplit("//" + (host_kopf or "")).hostname
    except ValueError:
        return False
    return adresse in ("127.0.0.1", "::1") and name in LOKALE_NAMEN


HEIMNETZ_ENDUNGEN = (".local", ".lan", ".home", ".fritz.box", ".home.arpa")


def heimnetz_name(host_kopf):
    """Ohne Kennwort nur IP-Adressen und Heimnetz-Namen annehmen (gegen DNS-Rebinding)."""
    try:
        name = (urlsplit("//" + (host_kopf or "")).hostname or "").rstrip(".")
    except ValueError:
        return False
    if not name:
        return False
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return "." not in name or name.endswith(HEIMNETZ_ENDUNGEN) or name == socket.getfqdn().lower()


def anmeldung_ok(kopf, gespeichert):
    if not kopf or not kopf.startswith("Basic "):
        return False
    try:
        _, _, gegeben = base64.b64decode(kopf[6:], validate=True).decode("utf-8").partition(":")
    except (ValueError, UnicodeDecodeError):
        return False
    return kennwort_passt(gegeben, gespeichert)


class Dienst:
    """Alles, was die Webseite lesen und ändern kann."""

    def __init__(self, konfig, engine, publisher, ble=None, icon=None):
        self.konfig, self.engine, self.publisher, self.ble, self.icon = konfig, engine, publisher, ble, icon
        self.beenden = lambda: None

    def status(self, lokal):
        cfg = self.konfig.get()
        e, jetzt = self.engine, self.engine.uhr()
        with e.lock:
            gesehen, zustand = dict(e.gesehen), dict(e.zustand)
            stoerung = "; ".join(t for t in e.stoerung.values() if t)
            log = list(e.ereignisse)
        personen = []
        for p in cfg["personen"]:
            geraete = []
            for g in p["geraete"]:
                s = gesehen.get(g["id"])
                geraete.append(dict(g, alter=int(jetzt - s[0]) if s else None, rssi=s[1] if s else None))
            personen.append({"id": p["id"], "name": p["name"], "z": zustand.get(p["id"]), "geraete": geraete})
        m = dict(cfg["mqtt"], passwort="")
        web = {"port": cfg["web"]["port"]}
        return {"version": APP_VERSION, "lokal": lokal, "dienst": bool(os.environ.get("BTA_DIENST")),
                "kennwort_gesetzt": bool(cfg["web"]["kennwort_hash"]),
                "kennwort_fragen": not cfg["web"]["kennwort_gefragt"], "personen": personen, "arten": ARTEN, "stoerung": stoerung,
                "log": log[::-1], "pfad": self.konfig.pfad,
                "mqtt": dict(self.publisher.state, aktiv=cfg["mqtt"]["aktiv"]),
                "einstellungen": {"mqtt": m, "web": web, "abwesend_nach_s": cfg["abwesend_nach_s"],
                                  "abfrage_alle_s": cfg["abfrage_alle_s"], "autostart": autostart.aktiv(),
                                  "autostart_moeglich": autostart.MOEGLICH}}

    def _mqtt_werte(self, m):
        alt = self.konfig.get()["mqtt"]
        port = int(m["port"])
        if not 0 < port < 65536:
            raise ValueError("Der MQTT-Port muss zwischen 1 und 65535 liegen.")
        neu = {k: str(m[k]).strip() for k in ("host", "benutzer", "basis_topic", "client_id")}
        neu.update(port=port, aktiv=bool(m["aktiv"]), retain=bool(m["retain"]))
        neu["passwort"] = "" if m.get("passwort_loeschen") else (str(m.get("passwort") or "") or alt["passwort"])
        # Ohne Kennwort darf das gespeicherte MQTT-Passwort nicht an einen anderen Broker gehen.
        if (not self.konfig.get()["web"]["kennwort_hash"] and not m.get("passwort")
                and (neu["host"], neu["port"]) != (alt["host"], alt["port"])):
            neu["passwort"] = ""
        return neu

    def einstellen(self, d):
        neu = self._mqtt_werte(d["mqtt"])
        weg, alle, port = int(d["abwesend_nach_s"]), int(d["abfrage_alle_s"]), int(d["web"]["port"])
        if not (weg >= 30 and 5 <= alle <= weg / 2):
            raise ValueError("„Abwesend nach“ mindestens 30 s, „Abfrage alle“ mindestens 5 s und höchstens die Hälfte.")
        if not 1024 <= port < 65536:
            raise ValueError("Der Port der Webseite muss zwischen 1024 und 65535 liegen.")
        pw = str(d["web"].get("kennwort") or "")
        if pw and len(pw) < 8:
            raise ValueError("Das Kennwort braucht mindestens 8 Zeichen.")
        with self.konfig.lock:
            k = self.konfig.daten
            k["mqtt"].update(neu)
            k["web"]["port"] = port
            k.update(abwesend_nach_s=weg, abfrage_alle_s=alle)
            self.konfig.speichern()
        if pw or d["web"].get("kennwort_entfernen"):
            self.konfig.kennwort_setzen("" if d["web"].get("kennwort_entfernen") else pw)
        autostart.setzen(bool(d.get("autostart")))
        self.publisher.reload()
        self.engine.log("Einstellungen gespeichert")

    def aktion(self, name, d):
        if name == "person":
            return {"id": self.konfig.person_neu(str(d["name"]))}
        if name == "geraet":
            self.konfig.geraet_neu(d["person"], str(d["bezeichnung"]), d["art"], str(d["wert"]),
                                   int(d.get("min_rssi") or -100))
        elif name == "loeschen":
            if "person" in d:
                self.konfig.person_weg(d["person"])
            else:
                self.konfig.geraet_weg(d["geraet"])
        elif name == "einstellungen":
            self.einstellen(d)
        elif name == "test_broker":
            m = self._mqtt_werte(d["mqtt"])
            r = mqtt.test_broker(m["host"], m["port"], m["benutzer"], m["passwort"], m["client_id"])
            return {"text": "Verbindung erfolgreich." if r["ok"] else "Fehlgeschlagen: " + r["fehler"]}
        elif name == "test_abfrage":
            mac = mac_normal(str(d["wert"]))
            if not mac:
                raise ValueError("Bitte zuerst eine Bluetooth-Adresse eingeben.")
            if not self.ble:
                raise ValueError("Im Demo-Modus nicht verfügbar.")
            ok, info = abfragen(mac)
            kurz = {True: "Gerät erreichbar", False: "Gerät nicht erreichbar", None: "Abfrage nicht möglich"}[ok]
            return {"text": f"{kurz} ({info})"}
        elif name == "anlernen":
            if not self.ble:
                raise ValueError("Im Demo-Modus nicht verfügbar.")
            if d.get("ende"):
                self.ble.anlernen_bis, self.ble.nah = 0, {}
            else:
                self.ble.anlernen(30)
        elif name == "kennwort":
            # erste Vergabe (oder "ohne Kennwort weiter"); später nur über die Einstellungen
            if self.konfig.get()["web"]["kennwort_hash"]:
                raise ValueError("Es ist schon ein Kennwort vergeben.")
            self.konfig.kennwort_setzen(str(d.get("kennwort") or ""))
        elif name == "beenden":
            if os.environ.get("BTA_DIENST"):
                raise ValueError("Läuft als Dienst. Stoppen mit: sudo systemctl stop bt-anwesenheit")
            self.engine.log("Beenden über die Webseite")
            threading.Timer(0.5, self.beenden).start()
        else:
            raise KeyError(name)
        return {"ok": True}

    def anlern_liste(self):
        nah = {}
        if self.ble:
            if time.time() < self.ble.anlernen_bis:
                nah = dict(self.ble.nah)
            else:
                self.ble.nah = {}
        return {"geraete": {a: {"name": n, "rssi": r, "ibeacon": b} for a, (n, r, b) in nah.items()}}


class Handler(BaseHTTPRequestHandler):
    server_version = "BT-Anwesenheit"
    timeout = 20

    def log_message(self, *args):  # in der Mac-App gibt es keine Konsole
        pass

    def _antwort(self, code, daten, typ="application/json; charset=utf-8", kopf=()):
        if not isinstance(daten, bytes):
            daten = json.dumps(daten, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in kopf:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(daten)

    def _darf(self):
        host = self.headers.get("Host")
        self.lokal = ist_lokal(self.client_address[0], host)
        gespeichert = self.server.dienst.konfig.get()["web"]["kennwort_hash"]
        if self.lokal:
            return True
        if not gespeichert:
            if heimnetz_name(host):
                return True
            self._antwort(403, {"fehler": "Bitte über die IP-Adresse aufrufen."})
            return False
        kopf = self.headers.get("Authorization")
        if kopf and (kopf, gespeichert) == self.server.angemeldet:
            return True
        if anmeldung_ok(kopf, gespeichert):
            self.server.angemeldet = (kopf, gespeichert)  # spart das Rechnen bei jeder Abfrage
            return True
        if kopf:
            time.sleep(1)  # bremst das Durchprobieren
        self._antwort(401, {"fehler": "Anmeldung nötig"},
                      kopf=[("WWW-Authenticate", 'Basic realm="BT-Anwesenheit-MK1", charset="UTF-8"')])
        return False

    def do_GET(self):
        d = self.server.dienst
        pfad = urlsplit(self.path).path
        if pfad == "/icon.png" and d.icon and os.path.isfile(d.icon):
            with open(d.icon, "rb") as f:
                return self._antwort(200, f.read(), "image/png")
        if not self._darf():
            return
        if pfad == "/":
            self._antwort(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif pfad == "/api/status":
            self._antwort(200, d.status(self.lokal))
        elif pfad == "/api/anlernen":
            self._antwort(200, d.anlern_liste())
        else:
            self._antwort(404, {"fehler": "Nicht gefunden"})

    def do_POST(self):
        if not self._darf():
            return
        # gegen Aufrufe von fremden Webseiten aus
        herkunft = self.headers.get("Origin")
        if (self.headers.get("Content-Type", "").split(";")[0] != "application/json"
                or (herkunft and urlsplit(herkunft).netloc != self.headers.get("Host"))):
            return self._antwort(403, {"fehler": "Abgelehnt"})
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            if not 0 <= laenge <= 20000:
                return self._antwort(413, {"fehler": "Zu groß"})
            daten = json.loads(self.rfile.read(laenge) or b"{}")
            name = urlsplit(self.path).path.removeprefix("/api/")
            self._antwort(200, self.server.dienst.aktion(name, daten))
        except KeyError:
            self._antwort(400, {"fehler": "Unbekannte oder unvollständige Anfrage"})
        except (ValueError, TypeError, AttributeError) as e:
            self._antwort(400, {"fehler": str(e)})
        except OSError as e:
            self._antwort(500, {"fehler": str(e)})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"  # Windows würde den Port sonst doppelt vergeben

    def __init__(self, adresse, dienst):
        super().__init__(adresse, Handler)
        self.dienst = dienst
        self.angemeldet = None
        dienst.beenden = self.shutdown
