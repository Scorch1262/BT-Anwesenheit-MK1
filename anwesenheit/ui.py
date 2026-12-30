"""Oberfläche (Tkinter) im Stil der Dashboards: dunkel, Raster, Amber/Teal."""

import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from . import APP_NAME, APP_VERSION, autostart, mqtt
from .konfig import ARTEN
from .scanner import abfragen

BG, BG2, PANEL, PANEL2 = "#0b0e11", "#11161b", "#151b21", "#1b232b"
LINE, LINE2 = "#26313b", "#33414d"
TXT, DIM, MUTE = "#d9e1e8", "#8796a3", "#5d6b77"
AMBER, AMBER2, TEAL, RED = "#f5a524", "#ffc463", "#2dd4bf", "#f26d6d"

if sys.platform == "win32":
    SANS, MONO = "Segoe UI", "Consolas"
elif sys.platform == "darwin":
    SANS, MONO = "Helvetica Neue", "Menlo"
else:
    SANS, MONO = "DejaVu Sans", "DejaVu Sans Mono"


def stil(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TXT, fieldbackground=BG2, bordercolor=LINE2,
                lightcolor=LINE, darkcolor=LINE, troughcolor=BG2, font=(SANS, 10),
                insertcolor=TXT, selectbackground=AMBER, selectforeground=BG)
    s.configure("TButton", background=PANEL2, padding=(14, 6))
    s.map("TButton", background=[("active", LINE2)])
    s.configure("Amber.TButton", background=AMBER, foreground=BG)
    s.map("Amber.TButton", background=[("active", AMBER2)])
    s.configure("TNotebook", borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background=BG2, foreground=DIM, padding=(18, 8))
    s.map("TNotebook.Tab", background=[("selected", PANEL2)], foreground=[("selected", AMBER)])
    s.configure("Treeview", background=PANEL, fieldbackground=PANEL, rowheight=28)
    s.configure("Treeview.Heading", background=PANEL2, foreground=DIM)
    s.map("Treeview", background=[("selected", LINE2)], foreground=[("selected", AMBER2)])
    s.configure("TCheckbutton", background=BG)
    s.map("TCheckbutton", background=[("active", BG)], indicatorbackground=[("selected", TEAL), ("!selected", BG2)])
    s.configure("TCombobox", arrowcolor=TXT, background=PANEL2)
    s.map("TCombobox", fieldbackground=[("readonly", BG2)], foreground=[("readonly", TXT)],
          selectbackground=[("readonly", BG2)], selectforeground=[("readonly", TXT)])
    root.option_add("*TCombobox*Listbox.background", BG2)
    root.option_add("*TCombobox*Listbox.foreground", TXT)


class Dialog(tk.Toplevel):
    def __init__(self, eltern, titel):
        super().__init__(eltern)
        self.title(titel)
        self.configure(bg=BG, padx=18, pady=16)
        self.resizable(False, False)
        self.transient(eltern)

    def zeigen(self):
        self.wait_visibility()
        self.grab_set()


class GeraetDialog(Dialog):
    def __init__(self, app, pid):
        super().__init__(app.root, "Gerät eintragen")
        self.app, self.pid = app, pid
        self.arten = list(ARTEN)
        self.art = ttk.Combobox(self, values=list(ARTEN.values()), state="readonly", width=48)
        self.art.current(0)
        self.bez, self.wert, self.rssi = ttk.Entry(self, width=50), ttk.Entry(self, width=50), ttk.Entry(self, width=8)
        self.rssi.insert(0, "-100")
        for i, (text, w) in enumerate((("Bezeichnung", self.bez), ("Art", self.art), ("Kennung", self.wert),
                                       ("Mindest-Signal (dBm, nur BLE)", self.rssi))):
            ttk.Label(self, text=text, foreground=DIM).grid(row=i, column=0, sticky="w", padx=(0, 12), pady=4)
            w.grid(row=i, column=1, sticky="w", pady=4)
        ttk.Label(self, foreground=MUTE, justify="left", text=(
            "Die Bluetooth-Adresse steht am Gerät selbst:\n"
            "iPhone/iPad: Einstellungen > Allgemein > Info > Bluetooth\n"
            "Apple Watch: Einstellungen > Allgemein > Info > Bluetooth")).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(8, 10))
        leiste = ttk.Frame(self)
        leiste.grid(row=5, column=0, columnspan=2, sticky="e")
        ttk.Button(leiste, text="In der Nähe anlernen", command=self.anlernen).pack(side="left", padx=4)
        ttk.Button(leiste, text="Abfrage testen", command=self.testen).pack(side="left", padx=4)
        ttk.Button(leiste, text="Speichern", style="Amber.TButton", command=self.speichern).pack(side="left", padx=4)
        self.zeigen()

    def speichern(self):
        try:
            self.app.konfig.geraet_neu(self.pid, self.bez.get(), self.arten[self.art.current()],
                                       self.wert.get(), int(self.rssi.get() or -100))
        except ValueError as e:
            messagebox.showerror("Eingabe", str(e), parent=self)
            return
        self.app.personen_fuellen()
        self.destroy()

    def testen(self):
        from .konfig import mac_normal
        mac = mac_normal(self.wert.get())
        if not mac:
            messagebox.showinfo("Test", "Bitte zuerst eine Bluetooth-Adresse eingeben.", parent=self)
            return

        def arbeit():
            ok, info = abfragen(mac)
            text = {True: "Gerät erreichbar", False: "Gerät nicht erreichbar", None: "Abfrage nicht möglich"}[ok]
            self.app.root.after(0, lambda: self.winfo_exists() and messagebox.showinfo(
                "Test", f"{text}\n({info})", parent=self))

        threading.Thread(target=arbeit, daemon=True).start()

    def anlernen(self):
        if not self.app.ble:
            messagebox.showinfo("Anlernen", "Im Demo-Modus nicht verfügbar.", parent=self)
            return
        AnlernDialog(self)


class AnlernDialog(Dialog):
    def __init__(self, ziel):
        super().__init__(ziel, "In der Nähe anlernen")
        self.ziel, self.ble = ziel, ziel.app.ble
        ttk.Label(self, justify="left", text=(
            "Halte das Gerät direkt an diesen Rechner.\n"
            "Angezeigt werden nur sehr starke Signale, gespeichert wird nur deine Auswahl.")).pack(anchor="w")
        self.liste = ttk.Treeview(self, columns=("name", "kennung", "rssi"), show="headings", height=6)
        for c, t, b in (("name", "Name", 200), ("kennung", "Kennung", 290), ("rssi", "dBm", 60)):
            self.liste.heading(c, text=t)
            self.liste.column(c, width=b)
        self.liste.pack(pady=10)
        ttk.Button(self, text="Übernehmen", style="Amber.TButton", command=self.nehmen).pack(anchor="e")
        self.daten = {}
        self.ble.anlernen(30)
        self.zeigen()
        self.auffrischen()

    def auffrischen(self):
        if not self.winfo_exists():
            return
        self.daten = dict(self.ble.nah)
        for adr, (name, rssi, _) in self.daten.items():
            werte = (name or "(ohne Name)", adr, rssi)
            if self.liste.exists(adr):
                self.liste.item(adr, values=werte)
            else:
                self.liste.insert("", "end", iid=adr, values=werte)
        self.after(1000, self.auffrischen)

    def nehmen(self):
        auswahl = self.liste.selection()
        if not auswahl:
            return
        adr = auswahl[0]
        name, _, beacon = self.daten[adr]
        art, wert = ("ibeacon", beacon) if beacon else ("ble_adresse", adr)
        z = self.ziel
        z.art.current(z.arten.index(art))
        z.wert.delete(0, "end")
        z.wert.insert(0, wert)
        if not z.bez.get():
            z.bez.insert(0, name)
        self.destroy()

    def destroy(self):
        self.ble.anlernen_bis = 0
        self.ble.nah = {}
        super().destroy()
        if self.ziel.winfo_exists():
            self.ziel.grab_set()


class App:
    def __init__(self, root, konfig, engine, publisher, ble=None):
        self.root, self.konfig, self.engine, self.publisher, self.ble = root, konfig, engine, publisher, ble
        root.title(f"{APP_NAME} v{APP_VERSION}")
        root.geometry("1040x680")
        root.minsize(860, 560)
        root.configure(bg=BG)
        stil(root)

        kopf = tk.Frame(root, bg=BG2, height=58)
        kopf.pack(fill="x")
        kopf.pack_propagate(False)
        tk.Label(kopf, text="ANWESENHEIT", bg=BG2, fg=AMBER, font=(MONO, 16, "bold")).pack(side="left", padx=(20, 8))
        tk.Label(kopf, text=f"MK1  v{APP_VERSION}", bg=BG2, fg=MUTE, font=(MONO, 10)).pack(side="left")
        self.l_mqtt = tk.Label(kopf, bg=PANEL2, font=(MONO, 10), padx=10, pady=4)
        self.l_mqtt.pack(side="right", padx=(6, 20))
        self.l_bt = tk.Label(kopf, bg=PANEL2, font=(MONO, 10), padx=10, pady=4)
        self.l_bt.pack(side="right", padx=6)
        tk.Frame(root, bg=AMBER, height=2).pack(fill="x")

        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True, padx=14, pady=14)
        self.nb = nb
        seiten = [ttk.Frame(nb) for _ in range(4)]
        for f, t in zip(seiten, ("Übersicht", "Personen", "Einstellungen", "Protokoll")):
            nb.add(f, text=t)
        self._uebersicht(seiten[0])
        self._personen(seiten[1])
        self._einstellungen(seiten[2])
        self._protokoll(seiten[3])
        self.personen_fuellen()
        self.auffrischen()

    # ---- Übersicht ----------------------------------------------------
    def _uebersicht(self, f):
        self.flaeche = tk.Canvas(f, bg=BG, highlightthickness=0)
        self.flaeche.pack(fill="both", expand=True)

    def zeichnen(self):
        c = self.flaeche
        c.delete("all")
        w, h = max(c.winfo_width(), 800), max(c.winfo_height(), 400)
        for x in range(0, w, 28):
            c.create_line(x, 0, x, h, fill="#12181e")
        for y in range(0, h, 28):
            c.create_line(0, y, w, y, fill="#12181e")
        personen = self.konfig.get()["personen"]
        if not personen:
            c.create_text(w / 2, h / 2, fill=DIM, font=(SANS, 12), justify="center",
                          text="Noch keine Personen.\nLege sie im Reiter „Personen“ an.")
            return
        breite, hoehe, rand = 300, 150, 16
        spalten = max(1, (w - rand) // (breite + rand))
        jetzt = self.engine.uhr()
        for i, p in enumerate(personen):
            x = rand + (i % spalten) * (breite + rand)
            y = rand + (i // spalten) * (hoehe + rand)
            z = self.engine.zustand.get(p["id"])
            farbe = {1: TEAL, 0: MUTE, None: AMBER}[z]
            c.create_rectangle(x, y, x + breite, y + hoehe, fill=PANEL, outline=LINE2)
            c.create_rectangle(x, y, x + 5, y + hoehe, fill=farbe, outline="")
            c.create_text(x + 20, y + 24, anchor="w", text=p["name"], fill=TXT, font=(SANS, 14, "bold"))
            c.create_text(x + breite - 18, y + 36, anchor="e", text={1: "1", 0: "0", None: "?"}[z],
                          fill=farbe, font=(MONO, 34, "bold"))
            c.create_text(x + 20, y + 49, anchor="w", text={1: "anwesend", 0: "abwesend", None: "wird gesucht"}[z],
                          fill=farbe, font=(SANS, 10))
            for n, g in enumerate(p["geraete"][:3]):
                s = self.engine.gesehen.get(g["id"])
                if s:
                    alter = int(jetzt - s[0])
                    info = f"vor {alter} s" if alter < 120 else f"vor {alter // 60} min"
                    if s[1] is not None:
                        info += f"  {s[1]} dBm"
                else:
                    info = "noch nicht erkannt"
                yy = y + 84 + n * 22
                c.create_text(x + 20, yy, anchor="w", text=g["bezeichnung"][:18], fill=DIM, font=(SANS, 10))
                c.create_text(x + breite - 18, yy, anchor="e", text=info, fill=MUTE, font=(MONO, 9))

    # ---- Personen -------------------------------------------------------
    def _personen(self, f):
        leiste = ttk.Frame(f)
        leiste.pack(fill="x", pady=10)
        self.neu_name = ttk.Entry(leiste, width=24)
        self.neu_name.pack(side="left", padx=(0, 6))
        self.neu_name.bind("<Return>", lambda e: self.person_neu())
        ttk.Button(leiste, text="Person anlegen", style="Amber.TButton", command=self.person_neu).pack(side="left")
        ttk.Button(leiste, text="Löschen", command=self.loeschen).pack(side="right")
        ttk.Button(leiste, text="Gerät eintragen", command=self.geraet_neu).pack(side="right", padx=8)
        self.baum = ttk.Treeview(f, columns=("art", "wert"))
        for c, t, b in (("#0", "Person / Gerät", 240), ("art", "Art", 340), ("wert", "Kennung", 320)):
            self.baum.heading(c, text=t, anchor="w")
            self.baum.column(c, width=b)
        self.baum.pack(fill="both", expand=True)
        ttk.Label(f, foreground=MUTE, text="Trage nur Personen ein, die davon wissen und einverstanden sind.").pack(
            anchor="w", pady=(8, 0))

    def personen_fuellen(self):
        self.baum.delete(*self.baum.get_children())
        for p in self.konfig.get()["personen"]:
            self.baum.insert("", "end", iid="p" + p["id"], text=p["name"], open=True)
            for g in p["geraete"]:
                self.baum.insert("p" + p["id"], "end", iid="g" + g["id"], text=g["bezeichnung"],
                                 values=(ARTEN.get(g["art"], g["art"]), g["wert"]))

    def person_neu(self):
        try:
            pid = self.konfig.person_neu(self.neu_name.get())
        except ValueError as e:
            messagebox.showerror("Person", str(e))
            return
        self.neu_name.delete(0, "end")
        self.personen_fuellen()
        self.baum.selection_set("p" + pid)

    def geraet_neu(self):
        s = self.baum.selection()
        if not s:
            messagebox.showinfo("Gerät", "Bitte zuerst eine Person auswählen.")
            return
        iid = s[0] if s[0].startswith("p") else self.baum.parent(s[0])
        GeraetDialog(self, iid[1:])

    def loeschen(self):
        s = self.baum.selection()
        if not s or not messagebox.askyesno("Löschen", f"„{self.baum.item(s[0], 'text')}“ wirklich löschen?"):
            return
        (self.konfig.person_weg if s[0].startswith("p") else self.konfig.geraet_weg)(s[0][1:])
        self.personen_fuellen()

    # ---- Einstellungen ------------------------------------------------
    def _einstellungen(self, f):
        cfg = self.konfig.get()
        m = cfg["mqtt"]
        self.felder = {}
        self.v_aktiv = tk.BooleanVar(value=m["aktiv"])
        self.v_retain = tk.BooleanVar(value=m["retain"])
        self.v_auto = tk.BooleanVar(value=autostart.aktiv())
        ttk.Checkbutton(f, text="MQTT senden", variable=self.v_aktiv).grid(row=0, column=1, sticky="w", pady=(14, 4))
        zeilen = (("host", "Broker (IP oder Name)", m["host"]), ("port", "Port", m["port"]),
                  ("benutzer", "Benutzer", m["benutzer"]), ("passwort", "Passwort", m["passwort"]),
                  ("basis_topic", "Basis-Topic", m["basis_topic"]), ("client_id", "Client-ID", m["client_id"]),
                  ("abwesend_nach_s", "Abwesend nach (Sekunden)", cfg["abwesend_nach_s"]),
                  ("abfrage_alle_s", "Abfrage alle (Sekunden)", cfg["abfrage_alle_s"]))
        for i, (k, text, wert) in enumerate(zeilen, start=1):
            ttk.Label(f, text=text, foreground=DIM).grid(row=i, column=0, sticky="w", padx=(4, 16), pady=4)
            e = ttk.Entry(f, width=36, show="•" if k == "passwort" else "")
            e.insert(0, str(wert))
            e.grid(row=i, column=1, sticky="w", pady=4)
            self.felder[k] = e
        ttk.Checkbutton(f, text="Werte beim Broker speichern (retain)", variable=self.v_retain).grid(
            row=9, column=1, sticky="w", pady=4)
        a = ttk.Checkbutton(f, text="Mit Windows starten (minimiert)", variable=self.v_auto)
        a.grid(row=10, column=1, sticky="w", pady=4)
        if not autostart.MOEGLICH:
            a.state(["disabled"])
        leiste = ttk.Frame(f)
        leiste.grid(row=11, column=1, sticky="w", pady=14)
        ttk.Button(leiste, text="Speichern", style="Amber.TButton", command=self.speichern).pack(side="left")
        ttk.Button(leiste, text="Broker testen", command=self.broker_test).pack(side="left", padx=8)
        ttk.Label(f, foreground=MUTE, text=f"Daten: {self.konfig.pfad}").grid(row=12, column=0, columnspan=2,
                                                                          sticky="w", padx=4)

    def speichern(self):
        try:
            port = int(self.felder["port"].get())
            weg = int(self.felder["abwesend_nach_s"].get())
            alle = int(self.felder["abfrage_alle_s"].get())
            if not (0 < port < 65536 and weg >= 30 and 5 <= alle <= weg / 2):
                raise ValueError
        except ValueError:
            messagebox.showerror("Eingabe", "Port 1–65535, „Abwesend nach“ mindestens 30 s,\n"
                                            "„Abfrage alle“ mindestens 5 s und höchstens die Hälfte davon.")
            return
        with self.konfig.lock:
            d = self.konfig.daten
            for k in ("host", "benutzer", "passwort", "basis_topic", "client_id"):
                d["mqtt"][k] = self.felder[k].get().strip() if k != "passwort" else self.felder[k].get()
            d["mqtt"].update(port=port, aktiv=self.v_aktiv.get(), retain=self.v_retain.get())
            d.update(abwesend_nach_s=weg, abfrage_alle_s=alle)
            self.konfig.speichern()
        try:
            autostart.setzen(self.v_auto.get())
        except OSError as e:
            messagebox.showerror("Autostart", str(e))
        self.publisher.reload()
        self.engine.log("Einstellungen gespeichert")

    def broker_test(self):
        werte = [self.felder[k].get() for k in ("host", "port", "benutzer", "passwort", "client_id")]

        def arbeit():
            r = mqtt.test_broker(*werte)
            text = "Verbindung erfolgreich." if r["ok"] else "Fehlgeschlagen: " + r["fehler"]
            self.root.after(0, lambda: messagebox.showinfo("Broker", text))

        threading.Thread(target=arbeit, daemon=True).start()

    # ---- Protokoll ------------------------------------------------------
    def _protokoll(self, f):
        self.text = tk.Text(f, bg=PANEL, fg=TXT, font=(MONO, 10), relief="flat", padx=12, pady=10, state="disabled")
        self.text.pack(fill="both", expand=True)
        self._log_stand = None

    # ---- Takt -------------------------------------------------------------
    def auffrischen(self):
        self.engine.takt()
        self.zeichnen()
        stoer = [t for t in self.engine.stoerung.values() if t]
        self.l_bt.config(text="Bluetooth gestört" if stoer else "Bluetooth ok", fg=RED if stoer else TEAL)
        st, m = self.publisher.state, self.konfig.get()["mqtt"]
        if st["verbunden"]:
            self.l_mqtt.config(text="MQTT verbunden", fg=TEAL)
        elif m["aktiv"]:
            self.l_mqtt.config(text="MQTT getrennt", fg=RED)
        else:
            self.l_mqtt.config(text="MQTT aus", fg=MUTE)
        zeilen = list(self.engine.ereignisse)
        stand = (len(zeilen), zeilen[-1] if zeilen else "")
        if stand != self._log_stand:
            self._log_stand = stand
            self.text.config(state="normal")
            self.text.delete("1.0", "end")
            self.text.insert("end", "\n".join(zeilen))
            self.text.see("end")
            self.text.config(state="disabled")
        self.root.after(1000, self.auffrischen)
