"""Anwesenheit-MK1 – Start."""

import argparse
import sys
import tempfile
import os

from anwesenheit import APP_NAME, APP_VERSION
from anwesenheit.engine import Engine
from anwesenheit.konfig import Konfig
from anwesenheit.mqtt import MqttPublisher
from anwesenheit.scanner import Abfrager, BleScanner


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


def main():
    ap = argparse.ArgumentParser(prog=APP_NAME)
    ap.add_argument("--version", action="store_true")
    ap.add_argument("--selbsttest", action="store_true", help="prüft, ob alle Bausteine im Paket sind")
    ap.add_argument("--demo", action="store_true", help="Beispieldaten, ohne Bluetooth")
    ap.add_argument("--minimiert", action="store_true")
    args, _ = ap.parse_known_args()

    if args.version:
        print(APP_VERSION)
        return 0

    import tkinter as tk
    from anwesenheit.ui import App

    if args.selbsttest:
        from bleak import BleakScanner  # noqa: F401
        if sys.platform == "win32":
            import bleak.backends.winrt.scanner  # noqa: F401
        elif sys.platform == "darwin":
            import bleak.backends.corebluetooth.scanner  # noqa: F401
            import IOBluetooth  # noqa: F401
        tk.Tcl().eval("info patchlevel")
        return 0

    konfig = Konfig(os.path.join(tempfile.mkdtemp(), "config.json") if args.demo else None)
    engine = Engine(konfig)
    if konfig.fehler:
        engine.log(konfig.fehler)
    publisher = MqttPublisher(konfig.get, engine.mqtt_werte, engine.log)
    ble = abfrager = None
    if args.demo:
        demo_fuellen(konfig, engine)
    else:
        ble, abfrager = BleScanner(engine), Abfrager(engine)

    root = tk.Tk()
    App(root, konfig, engine, publisher, ble)
    for t in (publisher, ble, abfrager):
        if t:
            t.start()
    engine.log(f"{APP_NAME} v{APP_VERSION} gestartet")
    if args.minimiert:
        root.iconify()
    root.mainloop()

    publisher.stop()
    for t in (ble, abfrager):
        if t:
            t.ende.set()
    if publisher.is_alive():
        publisher.join(3)
    return 0


if __name__ == "__main__":
    sys.exit(main())
