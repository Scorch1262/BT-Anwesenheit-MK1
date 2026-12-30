# BT-Anwesenheit MK1 (v2.2.0)

Erkennt anhand mitgeführter Bluetooth-Geräte, ob eingetragene Personen zu Hause sind, und meldet das per MQTT.
Ein Programm für Windows, macOS und Linux, das eine Webseite im Netzwerk bereitstellt. Keine Kopplung.

![Übersicht](docs/uebersicht.png)

## Bauen
1. Inhalt des Ordners in ein GitHub-Repo hochladen (auch den versteckten Ordner `.github`).
2. Unter **Actions** läuft „Build EXE und Mac-App“. Die Pakete liegen danach unter **Releases**.

## Offline bauen
Ohne GitHub: Der Mac lädt die Pakete, ein Win10-PC baut die exe ohne Internet, und der Mac kann die App offline bauen.
Anleitung: [offline_build_kit/ANLEITUNG.md](offline_build_kit/ANLEITUNG.md)

## Umstieg von „Anwesenheit-MK1“
Personen und Einstellungen werden beim ersten Start übernommen. Die MQTT-Topics bleiben gleich.
Das alte Programm vorher beenden.

## Starten
`BT-Anwesenheit-MK1.exe` bzw. die Mac-App starten. Der Browser öffnet sich.

| Von | Adresse | Anmeldung |
|---|---|---|
| demselben Rechner | `http://localhost:8120` | keine |
| anderen Geräten im Netzwerk | `http://<IP-des-Rechners>:8120` | keine, solange kein Kennwort vergeben ist |

Beim ersten Aufruf kann ein Kennwort vergeben werden (oder „Ohne Kennwort weiter“). Ändern oder entfernen:
**Einstellungen**. Danach fragt der Browser nach Name und Kennwort, der Name ist beliebig.
Ohne Kennwort kann jeder im Netzwerk sehen, wer zu Hause ist, und alles ändern.
Vergessen: am Rechner selbst neu setzen, oder das Programm beenden und mit `--kennwort-loeschen` starten.

Windows fragt beim ersten Start nach der Firewall: „Private Netzwerke“ erlauben.
Die Seite läuft ohne Verschlüsselung (HTTP): nur im Heimnetz verwenden, keine Portweiterleitung ins Internet.

## Linux
Für Raspberry Pi OS (ab Bookworm), Debian und Ubuntu mit Bluetooth. Ordner auf den Rechner kopieren, dann:

```bash
sudo bash install.sh
```

Das Programm läuft als Dienst `bt-anwesenheit` und startet beim Booten mit (Internet für die Installation nötig).
`sudo bash install.sh --kennwort-loeschen` entfernt ein vergessenes Kennwort, `--entfernen` deinstalliert.

Beenden: Konsolenfenster schließen (Windows) oder **Einstellungen > Programm beenden**.

## Einrichten
1. **Personen:** Person anlegen, dann unter „Gerät eintragen“ ihre Geräte.
2. **Einstellungen:** Broker eintragen, „MQTT senden“ anhaken, speichern.

| Gerät | Art | Hinweis |
|---|---|---|
| iPhone, iPad, Android-Telefon | Bluetooth-Adresse | Bluetooth muss eingeschaltet sein. Mit „Abfrage testen“ prüfen. |
| Apple Watch | Bluetooth-Adresse | Antwortet nicht immer. Vorher testen. |
| Tags, manche Fitness-Bänder | BLE-Adresse, Name oder iBeacon | Über „In der Nähe anlernen“. Das Gerät muss selbst senden. |
| AirPods | – | Unzuverlässig, im Case meist still. Nicht empfohlen. |

Manche Fitbit- und Garmin-Modelle senden nicht, solange sie mit dem Telefon verbunden sind.
Android zeigt die Adresse meist unter Einstellungen > Über das Telefon > Status.

## MQTT
| Topic | Wert |
|---|---|
| `anwesenheit/<person>` | `1` anwesend, `0` abwesend |
| `anwesenheit/jemand` | `1`, wenn mindestens eine Person da ist |
| `anwesenheit/status` | `online` / `offline` |

Gesendet wird bei Änderung und zusätzlich jede Minute. Solange der Zustand unbekannt ist (kurz nach dem Start,
Bluetooth gestört), wird für die Person nichts gesendet, damit das Smarthome nicht fälschlich „alle weg“ schaltet.
Ohne „retain“ kommt der Wert nach einem Neustart des Smarthomes innerhalb einer Minute.

## Reichweite und mehrere Etagen
Ein Rechner deckt meist nur einen Teil des Hauses ab. Stelle ihn zentral auf.
Alternativ läuft das Programm auf einem zweiten Rechner mit eigenem Basis-Topic und eigener Client-ID
(z. B. `anwesenheit/oben`, `anwesenheit-oben`); das Smarthome verknüpft beide mit ODER.
Der Rechner muss dauerhaft laufen und darf nicht in den Ruhezustand gehen.

## Datenschutz
- Gemerkt werden nur eingetragene Geräte. Andere Signale werden sofort verworfen.
- „Anlernen“ (am Rechner mit dem Programm) zeigt nur sehr starke Signale und speichert davon nichts außer deiner Auswahl.
- Es gibt keine Bewegungsprofile; das Protokoll enthält nur an/ab der eingetragenen Personen und wird nicht gespeichert.
- Trage nur Personen ein, die davon wissen und einverstanden sind.

## macOS
Die App ist nicht notariell beglaubigt: beim ersten Start Rechtsklick > Öffnen (ggf. unter
Datenschutz & Sicherheit „Dennoch öffnen“) und den Bluetooth-Zugriff erlauben. Die App hat kein Dock-Symbol;
läuft sie schon, erreichst du sie im Browser unter `http://localhost:8120`.
BLE-Geräte zeigt macOS als UUID statt als Adresse; diese gilt nur auf diesem Mac.
