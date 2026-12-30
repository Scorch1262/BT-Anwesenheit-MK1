import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from anwesenheit.engine import Engine
from anwesenheit.konfig import Konfig, mac_normal, slug, uebernehmen, wert_normal
from anwesenheit.scanner import Abfrager, code_bewerten, ibeacon_uuid


class Uhr:
    t = 1000.0

    def __call__(self):
        return self.t


class Basis(unittest.TestCase):
    def setUp(self):
        self.pfad = os.path.join(tempfile.mkdtemp(), "c.json")
        self.k = Konfig(self.pfad)
        self.uhr = Uhr()
        self.e = Engine(self.k, self.uhr)
        self.pid = self.k.person_neu("Jörg Test")

    def lauf(self, sekunden):
        for _ in range(sekunden // 10):
            self.uhr.t += 10
            self.e.takt()


class Anwesenheit(Basis):
    def test_erkannt_und_wieder_weg(self):
        self.k.geraet_neu(self.pid, "Band", "ble_adresse", "aa-bb-cc-dd-ee-ff")
        self.e.gesund("ble")
        self.e.takt()
        self.assertEqual(self.e.mqtt_werte(), {})           # noch unbekannt
        self.e.ble_paket("AA:BB:CC:DD:EE:FF", "", -60)
        self.e.takt()
        self.assertEqual(self.e.mqtt_werte(), {"joerg_test": 1, "jemand": 1})
        self.lauf(200)
        self.assertEqual(self.e.mqtt_werte(), {"joerg_test": 0, "jemand": 0})

    def test_fremde_geraete_werden_nicht_gemerkt(self):
        self.k.geraet_neu(self.pid, "Band", "ble_adresse", "AA:BB:CC:DD:EE:FF")
        self.e.ble_paket("11:22:33:44:55:66", "Fremd", -30)
        self.assertEqual(self.e.gesehen, {})

    def test_bei_stoerung_keine_null(self):
        self.k.geraet_neu(self.pid, "Telefon", "klassisch", "AA:BB:CC:DD:EE:FF")
        self.e.gestoert("klassisch", "Adapter aus")
        self.lauf(600)
        self.assertEqual(self.e.mqtt_werte(), {})

    def test_ruhezustand_meldet_nicht_sofort_abwesend(self):
        self.k.geraet_neu(self.pid, "Band", "ble_adresse", "AA:BB:CC:DD:EE:FF")
        self.e.gesund("ble")
        self.e.ble_paket("AA:BB:CC:DD:EE:FF", "", -60)
        self.e.takt()
        self.uhr.t += 3600
        self.e.takt()
        self.assertEqual(self.e.mqtt_werte(), {})

    def test_abfrager(self):
        self.k.geraet_neu(self.pid, "Telefon", "klassisch", "AA:BB:CC:DD:EE:FF")
        Abfrager(self.e, lambda mac: (True, "")).runde()
        self.e.takt()
        self.assertEqual(self.e.mqtt_werte()["joerg_test"], 1)

    def test_min_rssi_und_name(self):
        self.k.geraet_neu(self.pid, "Tag", "ble_name", "mein tag", -70)
        self.e.ble_paket("X", "Mein Tag 1", -80)
        self.assertEqual(self.e.gesehen, {})
        self.e.ble_paket("X", "Mein Tag 1", -60)
        self.assertEqual(len(self.e.gesehen), 1)


class Helfer(unittest.TestCase):
    def test_uebernahme_alter_daten(self):
        d = tempfile.mkdtemp()
        alt, neu = os.path.join(d, "alt.json"), os.path.join(d, "neu", "config.json")
        Konfig(alt).person_neu("A")
        uebernehmen(neu, alt)
        self.assertEqual(Konfig(neu).get()["personen"][0]["name"], "A")

    def test_formate(self):
        self.assertEqual(mac_normal("aabb.ccdd.eeff"), "AA:BB:CC:DD:EE:FF")
        self.assertIsNone(mac_normal("abc"))
        self.assertEqual(slug("  Ömer B. "), "oemer_b")
        with self.assertRaises(ValueError):
            wert_normal("ibeacon", "x")

    def test_codes(self):
        self.assertTrue(code_bewerten(10061))
        self.assertFalse(code_bewerten(10060))
        self.assertIsNone(code_bewerten(10050))

    def test_ibeacon(self):
        d = {0x4C: bytes([2, 0x15]) + bytes(range(16)) + bytes(5)}
        self.assertEqual(ibeacon_uuid(d), "00010203-0405-0607-0809-0A0B0C0D0E0F")

    def test_speichern_und_laden(self):
        pfad = os.path.join(tempfile.mkdtemp(), "c.json")
        Konfig(pfad).person_neu("A")
        self.assertEqual(Konfig(pfad).get()["personen"][0]["name"], "A")


if __name__ == "__main__":
    unittest.main()
