import os
import socket
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from anwesenheit.konfig import STANDARD
from anwesenheit.mqtt import MqttPublisher


class Mqtt(unittest.TestCase):
    def test_sendet_an_broker(self):
        server = socket.create_server(("127.0.0.1", 0))
        daten = bytearray()

        def broker():
            c, _ = server.accept()
            daten.extend(c.recv(1024))
            c.sendall(b"\x20\x02\x00\x00")
            while True:
                d = c.recv(1024)
                if not d:
                    break
                daten.extend(d)

        threading.Thread(target=broker, daemon=True).start()
        cfg = {"mqtt": dict(STANDARD["mqtt"], aktiv=True, host="127.0.0.1", port=server.getsockname()[1])}
        p = MqttPublisher(lambda: cfg, lambda: {"person_1": 1}, lambda t: None)
        p.start()
        for _ in range(50):
            if b"anwesenheit/person_1" + b"1" in daten:
                break
            time.sleep(0.1)
        p.stop()
        p.join(5)
        self.assertIn(b"anwesenheit/person_1" + b"1", bytes(daten))
        self.assertIn(b"offline", bytes(daten))
        server.close()


if __name__ == "__main__":
    unittest.main()
