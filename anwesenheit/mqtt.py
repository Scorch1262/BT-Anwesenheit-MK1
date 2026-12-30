"""Minimaler MQTT-3.1.1-Client (nur Senden, QoS 0) ohne Fremdbibliotheken.

- Benutzername/Passwort
- Last Will: <basis>/status = offline, nach Verbindung online
- automatischer Neuaufbau der Verbindung
"""

import socket
import struct
import threading
import time


def _enc_str(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _enc_len(n):
    out = bytearray()
    while True:
        d = n % 128
        n //= 128
        if n:
            d |= 0x80
        out.append(d)
        if not n:
            return bytes(out)


CONNACK_TEXT = {
    1: "Protokollversion abgelehnt",
    2: "Client-ID abgelehnt",
    3: "Broker nicht verfügbar",
    4: "Benutzername oder Passwort falsch",
    5: "Nicht autorisiert",
}


class MqttError(Exception):
    pass


def topic_verbinden(basis, suffix):
    basis = (basis or "").strip("/")
    return f"{basis}/{suffix}" if basis else suffix


class MqttConnection:
    def __init__(self, host, port, client_id, user="", password="", keepalive=60,
                 will_topic=None, will_payload=b"offline", timeout=5.0, will_retain=False):
        self.host, self.port = host, int(port)
        self.client_id = client_id
        self.user, self.password = user, password
        self.keepalive = keepalive
        self.will_topic, self.will_payload = will_topic, will_payload
        self.timeout = timeout
        self.will_retain = will_retain
        self.sock = None
        self.lock = threading.Lock()
        self.last_tx = 0

    def connect(self):
        s = socket.create_connection((self.host, self.port), timeout=self.timeout)
        s.settimeout(self.timeout)
        flags = 0x02  # clean session
        payload = _enc_str(self.client_id)
        if self.will_topic:
            flags |= 0x04 | (0x20 if self.will_retain else 0)  # Will, QoS0
            payload += _enc_str(self.will_topic) + struct.pack(">H", len(self.will_payload)) + self.will_payload
        if self.user:
            flags |= 0x80
            payload += _enc_str(self.user)
            if self.password:
                flags |= 0x40
                payload += _enc_str(self.password)
        var = _enc_str("MQTT") + bytes([4, flags]) + struct.pack(">H", self.keepalive)
        body = var + payload
        s.sendall(b"\x10" + _enc_len(len(body)) + body)
        resp = b""
        while len(resp) < 4:
            chunk = s.recv(4 - len(resp))
            if not chunk:
                s.close()
                raise MqttError("Broker hat die Verbindung geschlossen")
            resp += chunk
        if resp[0] != 0x20:
            s.close()
            raise MqttError("Ungültige Antwort vom Broker")
        if resp[3] != 0:
            s.close()
            raise MqttError(CONNACK_TEXT.get(resp[3], f"Verbindung abgelehnt (Code {resp[3]})"))
        s.settimeout(None)
        self.sock = s
        self.last_tx = time.time()

    def publish(self, topic, payload, retain=False):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        body = _enc_str(topic) + payload
        hdr = 0x30 | (0x01 if retain else 0)
        pkt = bytes([hdr]) + _enc_len(len(body)) + body
        with self.lock:
            if not self.sock:
                raise MqttError("nicht verbunden")
            self.sock.sendall(pkt)
            self.last_tx = time.time()

    def ping(self):
        with self.lock:
            if self.sock:
                self.sock.sendall(b"\xc0\x00")
                self.last_tx = time.time()

    def disconnect(self):
        with self.lock:
            if self.sock:
                try:
                    self.sock.sendall(b"\xe0\x00")
                except OSError:
                    pass
                try:
                    self.sock.close()
                except OSError:
                    pass
            self.sock = None


class MqttPublisher(threading.Thread):
    """Hält die Verbindung und sendet die Anwesenheit (bei Änderung und regelmäßig erneut)."""

    ERNEUT_S = 60

    def __init__(self, cfg_getter, werte_getter, log):
        super().__init__(daemon=True, name="MQTT")
        self.cfg_getter = cfg_getter
        self.werte_getter = werte_getter      # -> {suffix: 0/1}
        self.log = log
        self.state = {"verbunden": False, "fehler": "", "gesendet": 0}
        self._ende = threading.Event()
        self._reload = threading.Event()

    def stop(self):
        self._ende.set()
        self._reload.set()

    def reload(self):
        self._reload.set()

    def run(self):
        backoff = 2
        while not self._ende.is_set():
            self._reload.clear()
            c = dict(self.cfg_getter()["mqtt"])
            if not c["aktiv"] or not c["host"]:
                self.state.update(verbunden=False, fehler="")
                self._reload.wait(1)
                continue
            conn = None
            try:
                status = topic_verbinden(c["basis_topic"], "status")
                conn = MqttConnection(c["host"], c["port"], c["client_id"], c["benutzer"], c["passwort"],
                                      will_topic=status, will_retain=c["retain"])
                conn.connect()
                conn.publish(status, "online", retain=c["retain"])
                self.state.update(verbunden=True, fehler="")
                self.log(f"MQTT verbunden mit {c['host']}:{c['port']}")
                backoff = 2
                self._serve(conn, c)
                conn.publish(status, "offline", retain=c["retain"])
            except (OSError, MqttError, ValueError) as e:
                msg = str(e) or e.__class__.__name__
                if self.state["fehler"] != msg:
                    self.log(f"MQTT: {msg}")
                self.state.update(verbunden=False, fehler=msg)
                self._reload.wait(backoff)
                backoff = min(backoff * 2, 60)
            finally:
                if conn:
                    conn.disconnect()
                self.state["verbunden"] = False

    def _serve(self, conn, c):
        conn.sock.settimeout(0.5)
        gesendet = {}
        while not self._ende.is_set() and not self._reload.is_set():
            try:
                if conn.sock.recv(256) == b"":
                    raise MqttError("Broker hat die Verbindung getrennt")
            except socket.timeout:
                pass
            now = time.time()
            werte = self.werte_getter()
            for suffix, wert in werte.items():
                alt = gesendet.get(suffix)
                if alt and alt[0] == wert and now - alt[1] < self.ERNEUT_S:
                    continue
                conn.publish(topic_verbinden(c["basis_topic"], suffix), str(wert), retain=c["retain"])
                gesendet[suffix] = (wert, now)
                self.state["gesendet"] += 1
            for suffix in list(gesendet):
                if suffix not in werte:
                    del gesendet[suffix]
            if now - conn.last_tx > 30:
                conn.ping()


def test_broker(host, port, user, password, client_id):
    conn = MqttConnection(host, port, client_id + "-test", user, password, timeout=5)
    try:
        conn.connect()
        conn.disconnect()
        return {"ok": True}
    except (OSError, MqttError, ValueError) as e:
        return {"ok": False, "fehler": str(e) or e.__class__.__name__}
