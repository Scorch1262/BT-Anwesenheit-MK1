# Anwesenheit-MK1 (v1.1.0)

Erkennt anhand mitgeführter Bluetooth-Geräte, ob eingetragene Personen zu Hause sind, und meldet das per MQTT.
Lokales Programm für Windows und macOS, keine Web-App, keine Kopplung.

![Übersicht](docs/uebersicht.png)

## Bauen
1. Inhalt des Ordners in ein GitHub-Repo hochladen (auch den versteckten Ordner `.github`).
2. Unter **Actions** läuft „Build EXE und Mac-App“. Die Pakete liegen danach unter **Releases**.

## Offline bauen
Ohne GitHub: Der Mac lädt die Pakete, ein Win10-PC baut die exe ohne Internet, und der Mac kann die App offline bauen.
Anleitung: [offline_build_kit/ANLEITUNG.md](offline_build_kit/ANLEITUNG.md)

## Einrichten
1. **Personen:** Person anlegen, auswählen, „Gerät eintragen“.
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
- „Anlernen“ zeigt nur sehr starke Signale und speichert davon nichts außer deiner Auswahl.
- Es gibt keine Bewegungsprofile; das Protokoll enthält nur an/ab der eingetragenen Personen und wird nicht gespeichert.
- Trage nur Personen ein, die davon wissen und einverstanden sind.

## macOS
Die App ist nicht notariell beglaubigt: beim ersten Start Rechtsklick > Öffnen (ggf. unter
Datenschutz & Sicherheit „Dennoch öffnen“) und den Bluetooth-Zugriff erlauben.
BLE-Geräte zeigt macOS als UUID statt als Adresse; diese gilt nur auf diesem Mac.
