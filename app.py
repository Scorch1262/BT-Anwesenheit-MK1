"""BT-Anwesenheit MK1 – startet Erkennung, MQTT und die Webseite."""

import argparse
import os
import signal
import socket
import sys
import tempfile
import threading
import urllib.request
import webbrowser

from anwesenheit import APP_NAME, APP_VERSION, autostart
from anwesenheit.engine import Engine
from anwesenheit.konfig import Konfig
from anwesenheit.mqtt import MqttPublisher
from anwesenheit.scanner import Abfrager, BleScanner
from anwesenheit.web import Dienst, Server


def demo_fuellen(konfig, engine):
    for name, geraete in (("Person 1", (("Telefon", "klassisch", "02:00:00:00:00:01", None),
                                        ("Uhr", "klassisch", "02:00:00:00:00:02", None))),
                          ("Person 2", (("Fitness-Band", "ble_adresse", "02:00:00:00:00:03", -71),)),
                          ("Person 3", (("Schlüssel-Tag", "ble_name", "Tag-Demo", None),))):
        pid = konfig.person_neu(name)
        for bez, art, wert, rssi in geraete:
            gid = konfig.geraet_neu(pid, bez, art, wert)
            if name != "Person 3":
                engine.gesehen[gid] = (engine.uhr(), rssi)
            else:
                engine.neu_seit[gid] = 0
    engine.gesund_seit = {"ble": 0, "klassisch": 0}


def netzwerk_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # sendet nichts, liefert nur die eigene Adresse
            return s.getsockname()[0]
    except OSError:
        return "<IP dieses Rechners>"


def laeuft_schon(port):
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                f"http://127.0.0.1:{port}/api/status", timeout=3) as r:
            return r.headers.get("Server", "").startswith("BT-Anwesenheit")
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(prog=APP_NAME)
    ap.add_argument("--version", action="store_true")
    ap.add_argument("--selbsttest", action="store_true", help="prüft, ob alle Bausteine im Paket sind")
    ap.add_argument("--demo", action="store_true", help="Beispieldaten, ohne Bluetooth")
    ap.add_argument("--kein-browser", action="store_true")
    ap.add_argument("--port", type=int)
    ap.add_argument("--kennwort-loeschen", action="store_true", help="Kennwort vergessen: entfernen und beenden")
    args, _ = ap.parse_known_args()

    if args.version:
        print(APP_VERSION)
        return 0
    if args.selbsttest:
        from bleak import BleakScanner  # noqa: F401
        if sys.platform == "win32":
            import bleak.backends.winrt.scanner  # noqa: F401
        elif sys.platform == "darwin":
            import bleak.backends.corebluetooth.scanner  # noqa: F401
            import IOBluetooth  # noqa: F401
        return 0

    konfig = Konfig(os.path.join(tempfile.mkdtemp(), "config.json") if args.demo else None)
    if args.kennwort_loeschen:
        konfig.kennwort_setzen("")
        print("Kennwort entfernt.")
        return 0
    port = args.port or konfig.get()["web"]["port"]
    engine = Engine(konfig)
    if konfig.fehler:
        engine.log(konfig.fehler)
    publisher = MqttPublisher(konfig.get, engine.mqtt_werte, engine.log)
    ble = abfrager = None
    if args.demo:
        demo_fuellen(konfig, engine)
    else:
        ble, abfrager = BleScanner(engine), Abfrager(engine)

    basis = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    dienst = Dienst(konfig, engine, publisher, ble, os.path.join(basis, "icon.png"))
    adresse = f"http://localhost:{port}/"
    try:
        server = Server(("0.0.0.0", port), dienst)
    except OSError as e:
        if laeuft_schon(port):
            webbrowser.open(adresse)
            return 0
        print(f"Port {port} ist nicht frei: {e}\nAnderen Port wählen: {APP_NAME} --port 8121")
        if sys.stdin and sys.stdin.isatty():
            input("Eingabetaste zum Schließen ...")
        return 1

    if not args.demo:
        try:
            autostart.umbenennen()
        except OSError as e:
            engine.log(f"Autostart nicht übernommen: {e}")

    ende = threading.Event()

    def auswerten():
        while not ende.is_set():
            engine.takt()
            ende.wait(1)

    threading.Thread(target=auswerten, daemon=True).start()
    for t in (publisher, ble, abfrager):
        if t:
            t.start()
    engine.log(f"{APP_NAME} v{APP_VERSION} gestartet")
    print(f"{APP_NAME} v{APP_VERSION}\n"
          f"  An diesem Rechner:  {adresse}\n"
          f"  Im Netzwerk:        http://{netzwerk_ip()}:{port}/\n"
          f"  Kennwort: {'vergeben' if konfig.get()['web']['kennwort_hash'] else 'keines (Seite ist im Netzwerk offen)'}\n"
          f"Zum Beenden dieses Fenster schließen oder Strg+C.", flush=True)
    if not args.kein_browser and (sys.platform in ("win32", "darwin") or os.environ.get("DISPLAY")):
        webbrowser.open(adresse)
    signal.signal(signal.SIGTERM, lambda *a: threading.Thread(target=server.shutdown).start())
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        ende.set()
        publisher.stop()
        for t in (ble, abfrager):
            if t:
                t.ende.set()
        if publisher.is_alive():
            publisher.join(3)
    return 0


if __name__ == "__main__":
    sys.exit(main())
