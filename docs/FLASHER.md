# Geräte im Browser flashen

<p>
  <img src="assets/jarvis-eye.png" alt="Jarvis Auge – Projektlogo" width="120">
</p>

Die öffentliche Flash-Seite liegt unter:

**https://diwie.github.io/public-jarvis-home-assistant/flasher/**

Sie nutzt [ESP Web Tools](https://esphome.github.io/esp-web-tools/) und WebSerial, um
kompilierte ESPHome-Firmware direkt aus einem Browser per USB auf die Geräte zu
schreiben. Voraussetzungen:

- Desktop-Browser mit WebSerial (Chrome, Edge oder Firefox; kein iOS)
- USB-Datenkabel (kein reines Ladekabel)
- Die Seite wird über HTTPS geladen

## Geräte

### Jarvis Display

- Hardware: ESP32-4848S040, ESP32-S3, 480 × 480, ST7701S, GT911
- Firmware: öffentlicher Demo-Build auf Basis ESPHome 2026.11.1
- Fallback-WLAN nach dem ersten Start: `Jarvis-Display-Setup`
- Passwort: `jarvis-setup`
- Danach über das Captive Portal die eigene WLAN-Verbindung einrichten

Das öffentliche Display-Firmware-Image verwendet ausschließlich generische
Entitäts-IDs der öffentlichen Beispielkonfiguration, unter anderem:

- `sensor.outside_temperature`, `sensor.outside_feels_like_temperature`,
  `sensor.outside_humidity`, `sensor.outside_wind_speed`,
  `sensor.outside_pressure`, `sensor.outside_cloud_coverage`,
  `sensor.weather_condition`
- `sensor.vacuum_battery`, `sensor.vacuum_current_room`,
  `sensor.vacuum_status`, `vacuum.robot_vacuum`,
  `button.vacuum_room_1`, `button.vacuum_smartplan`,
  `button.vacuum_after_meals`
- `todo.shopping_list`, `media_player.plexamp`,
  `script.jarvis_plex_playlists`
- `calendar.family`, `calendar.school`, `calendar.choir`, `calendar.extra`

Für eigene Entitätsnamen muss die Firmware-Konfiguration angepasst und separat
kompiliert werden. Die öffentliche Firmware enthält keine privaten Entitäten,
Personennamen, Ortsbezüge, WLAN-Zugangsdaten oder Zugangsschlüssel.

### Jarvis Voice

- Hardware: M5Stack Atom VoiceS3R, ESP32-S3
- Firmware: öffentlicher Build des Voice-Satelliten mit Wake Word „Hey Jarvis“
- Fallback-WLAN nach dem ersten Start: `Jarvis-Voice-Setup`
- Passwort: `jarvis-setup`
- Nach der WLAN-Einrichtung in Home Assistant über ESPHome hinzufügen und der
  Assist-Pipeline zuweisen

## Erster Flash und Updates

Der erste Flash erfolgt per USB über die Flash-Seite. Dabei werden vorhandene
Daten auf dem Gerät gelöscht; vorher eine Sicherung anlegen. Nach dem Neustart
verbindet man sich mit dem jeweiligen Fallback-WLAN und richtet über das Captive
Portal das eigene WLAN ein. Spätere Updates können über ESPHome/OTA erfolgen.

Die öffentliche Demo-Firmware setzt bewusst **keine** API-Verschlüsselung und
**kein** OTA-Passwort. Geräte daher nur in einem lokalen, vertrauenswürdigen Netz
betreiben.

## Herkunft und Lizenzen

Die veröffentlichten Dateien unter `docs/flasher/firmware/` sind kompilierte
Binaries und ESP-Web-Tools-Manifeste, kein ESPHome-Quellcode. Sie wurden aus
einem bereinigten Build mit generischen Bezeichnungen und ohne Secrets erzeugt.
Das Display-Image nutzt die Schriftart DejaVuSans; die zugehörige Lizenz liegt
unter [`flasher/licenses/LICENSE_DEJAVU.txt`](flasher/licenses/LICENSE_DEJAVU.txt).
