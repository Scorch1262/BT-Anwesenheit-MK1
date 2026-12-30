# Änderungen

## 2.2.0
- Zugriff aus dem Netzwerk ohne Kennwort; beim ersten Aufruf kann eines vergeben werden
- Das automatisch erzeugte Passwort aus 2.0.0/2.1.0 entfällt
- Linux: `install.sh` richtet das Programm als Dienst ein

## 2.1.0
- Neuer Name: BT-Anwesenheit MK1 (Daten und Autostart werden übernommen)
- Behoben: Beim Autostart unter Windows öffnet sich kein Browserfenster mehr

## 2.0.0
- Bedienung als Webseite im Netzwerk (Port 8120) statt Desktop-Fenster
- Zugangs-Passwort für Zugriffe aus dem Netzwerk

## 1.1.1
- Offline-Kit: Mac-Skripte suchen ein passendes Python (ab 3.10) und melden ein zu altes verständlich

## 1.1.0
- Offline-Build-Kit für Windows-exe und Mac-App

## 1.0.0
- Erste Version: Anwesenheit eingetragener Personen per Bluetooth, ohne Kopplung
- MQTT (1/0 je Person, `jemand`, `status`)
- Windows-exe und Mac-App über GitHub Actions
