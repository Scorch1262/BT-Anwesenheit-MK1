import base64
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from anwesenheit.engine import Engine
from anwesenheit.konfig import Konfig
from anwesenheit.mqtt import MqttPublisher
from anwesenheit.web import Dienst, Server, ist_lokal

OEFFNER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Web(unittest.TestCase):
    def setUp(self):
        self.k = Konfig(os.path.join(tempfile.mkdtemp(), "c.json"))
        e = Engine(self.k)
        p = MqttPublisher(self.k.get, e.mqtt_werte, e.log)
        self.s = Server(("127.0.0.1", 0), Dienst(self.k, e, p))
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.s.server_address[1]}/"

    def tearDown(self):
        self.s.shutdown()
        self.s.server_close()

    def ruf(self, pfad, daten=None, **kopf):
        h = {k.replace("_", "-"): v for k, v in kopf.items()}
        if daten is not None:
            h.setdefault("Content-Type", "application/json")
            daten = json.dumps(daten).encode()
        try:
            with OEFFNER.open(urllib.request.Request(self.url + pfad, daten, h), timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_anlegen_und_status(self):
        code, body = self.ruf("api/person", {"name": "Person 1"})
        self.assertEqual(code, 200)
        pid = json.loads(body)["id"]
        code, _ = self.ruf("api/geraet", {"person": pid, "bezeichnung": "T", "art": "klassisch",
                                          "wert": "aabbccddeeff"})
        self.assertEqual(code, 200)
        s = json.loads(self.ruf("api/status")[1])
        self.assertEqual(s["personen"][0]["geraete"][0]["wert"], "AA:BB:CC:DD:EE:FF")
        self.assertEqual(s["einstellungen"]["mqtt"]["passwort"], "")

    def test_netzwerk_erst_offen_dann_mit_kennwort(self):
        netz = {"Host": "192.168.200.5:8120"}
        code, body = self.ruf("api/status", **netz)
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["kennwort_fragen"])
        self.assertEqual(self.ruf("api/kennwort", {"kennwort": "kurz"}, **netz)[0], 400)
        self.assertEqual(self.ruf("api/kennwort", {"kennwort": "geheim-123"}, **netz)[0], 200)
        self.assertEqual(self.ruf("api/status", **netz)[0], 401)
        auth = "Basic " + base64.b64encode(b"x:geheim-123").decode()
        for _ in range(2):
            self.assertEqual(self.ruf("api/status", Authorization=auth, **netz)[0], 200)
        with open(self.k.pfad, encoding="utf-8") as f:
            self.assertNotIn("geheim-123", f.read())
        self.k.kennwort_setzen("")
        self.assertEqual(self.ruf("api/status", **netz)[0], 200)

    def test_mqtt_passwort_nicht_an_fremden_broker(self):
        with self.k.lock:
            self.k.daten["mqtt"].update(host="broker.lan", passwort="mqtt-geheim")
        m = self.k.get()["mqtt"]
        self.assertEqual(self.s.dienst._mqtt_werte(dict(m, passwort=""))["passwort"], "mqtt-geheim")
        self.assertEqual(self.s.dienst._mqtt_werte(dict(m, passwort="", host="anderer"))["passwort"], "")

    def test_ohne_kennwort_weiter(self):
        self.assertEqual(self.ruf("api/kennwort", {"kennwort": ""})[0], 200)
        s = json.loads(self.ruf("api/status")[1])
        self.assertFalse(s["kennwort_fragen"])
        self.assertFalse(s["kennwort_gesetzt"])

    def test_fremder_name_ohne_kennwort(self):
        self.assertEqual(self.ruf("api/status", Host="boese.example:8120")[0], 403)
        self.assertEqual(self.ruf("api/status", Host="raspberrypi.local:8120")[0], 200)

    def test_fremde_webseite_wird_abgelehnt(self):
        self.assertEqual(self.ruf("api/person", {"name": "X"}, Origin="http://boese.example")[0], 403)
        self.assertEqual(self.ruf("api/person", {"name": "X"}, Content_Type="text/plain")[0], 403)

    def test_fehler(self):
        self.assertEqual(self.ruf("api/person", {})[0], 400)
        self.assertEqual(self.ruf("api/gibtsnicht", {})[0], 400)

    def test_lokal(self):
        self.assertTrue(ist_lokal("127.0.0.1", "localhost:8120"))
        self.assertFalse(ist_lokal("127.0.0.1", "boese.example:8120"))
        self.assertFalse(ist_lokal("192.168.200.7", "localhost:8120"))


if __name__ == "__main__":
    unittest.main()
