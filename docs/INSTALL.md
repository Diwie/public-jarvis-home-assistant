# Installation

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Diwie&repository=public-jarvis-home-assistant&category=integration)

## Voraussetzungen

- Home Assistant 2026.11 oder neuer (für den integrierten Marketplace)
- Für die Marketplace-Installation: öffentliches GitHub-Repository und eine
  GitHub-Verbindung in Home Assistant
- Alternativ SSH-Zugang (z. B. Advanced SSH & Web Terminal) mit `python3`

## Variante A: Browser / Home Assistant Marketplace

1. In Home Assistant **Einstellungen > Marketplace** öffnen und die
   Marketplace-Warnung bestätigen. Alternativ den Button oben anklicken:
   Er öffnet `Diwie/public-jarvis-home-assistant` direkt im Marketplace und
   bietet es bei Bedarf als Custom Repository (Kategorie **Integration**) an.
2. Alternativ manuell oben rechts **Add from link** öffnen und
   `https://github.com/Diwie/public-jarvis-home-assistant` hinzufügen
   (Typ **Integration**, falls die Erkennung nachfragt).
3. Das Repository öffnen und **Install** auswählen.
4. Im Einrichtungsdialog **Jarvis lokal einrichten (ohne Broker)** wählen,
   Wetterentität und Einkaufsliste auswählen und abschließen.
5. **Home Assistant neu starten**, damit die mitgelieferten Satzmuster unter
   `/config/custom_sentences/de/` geladen werden.
6. Optional erneut **Einstellungen > Geräte & Dienste > Diwie AI Broker >
   Konfigurieren** öffnen, um Kalender, Kiosk-, Sauger-, Kühlschrank-, Musik-
   und Radio-Entitäten im Browser zuzuweisen.

Die Integration registriert alle lokalen Intents selbst; `configuration.yaml`
und `intents.yaml` müssen für die lokalen Funktionen nicht mehr geändert werden.
Ein separater Diwie AI Broker kann später über denselben Einrichtungsdialog
verbunden werden.

## Variante B: SSH-Installer

Der SSH-Weg nutzt `install.sh` und das versionierte ZIP-Paket unter `dist/`.
Der Installer prüft die SHA256-Summe, sichert bestehende Dateien und installiert
Integration, Satzmuster und `/config/jarvis.json`.

### 1. Konfiguration vorbereiten

```bash
curl -fsSL https://raw.githubusercontent.com/Diwie/public-jarvis-home-assistant/v0.3.1/config/jarvis.config.example.json -o /config/jarvis.json
nano /config/jarvis.json
```

In `/config/jarvis.json` die Entitäten an die eigene Home-Assistant-Instanz
anpassen. Die Schlüssel und Beispiele stehen in
[`CUSTOMIZE.md`](CUSTOMIZE.md).

### 2. Installieren

```bash
curl -fsSL https://raw.githubusercontent.com/Diwie/public-jarvis-home-assistant/v0.3.1/install.sh | bash -s -- --config /config/jarvis.json
```

Bei Verwendung des Gitea-Spiegels die Basis-URL mitgeben:

```bash
BASE=https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main
curl -fsSL "$BASE/config/jarvis.config.example.json" -o /config/jarvis.json
curl -fsSL "$BASE/install.sh" | bash -s -- --base-url "$BASE" --config /config/jarvis.json
```

Optionen: `--dry-run`, `--package <zip>`, `--ha-config <pfad>`,
`--version <version>`, `--base-url <url>`.

### 3. Home Assistant neu starten

Nach dem Neustart sind die lokalen Intents aktiv. Optional lässt sich die
Integration im Browser unter **Einstellungen > Geräte & Dienste > Integration
hinzufügen > Diwie AI Broker** als „Jarvis lokal einrichten“ hinzufügen, um die
Einstellungen künftig über **Konfigurieren** zu bearbeiten.

### Optionales YAML für Broker-Wetter

Lokale Funktionen und die Broker-Verbindung laufen über die Oberfläche. Nur
wenn Wetterfragen bevorzugt über einen vorhandenen Broker mit
`prepared-weather`-Fähigkeit laufen sollen, kann zusätzlich in
`/config/configuration.yaml` eingetragen werden:

```yaml
diwie_ai_broker:
  weather_entity: weather.forecast_home
  weather_broker_instance_id: 00000000-0000-0000-0000-000000000000
```

## Deinstallation / Rückfall

Bei der SSH-Installation enthält `/config/jarvis-backup-<zeitstempel>/` die
vorherigen Dateien. Für einen Rückfall die gesicherten Dateien
`custom_components/diwie_ai_broker`, `custom_sentences/de`, `jarvis.json`
(und ggf. `intents.yaml`) zurückkopieren und Home Assistant neu starten.

Bei der Marketplace-Installation kann die Integration in der Marketplace-Ansicht
deinstalliert werden; `/config/jarvis.json` und die kopierten Satzmuster bleiben
dabei erhalten und können bei Bedarf manuell entfernt werden.

## Geräte per Browser flashen

Jarvis Display und Jarvis Voice können über ESP Web Tools direkt im Browser
geflasht werden:
**[Jarvis Geräte-Flasher öffnen](https://diwie.github.io/public-jarvis-home-assistant/flasher/)**.
Details und Hinweise stehen in [`FLASHER.md`](FLASHER.md).

## Demo-Video

[`media/jarvis-display-demo-2026-12-28.mp4`](../media/jarvis-display-demo-2026-12-28.mp4)
zeigt das Jarvis-Display mit Sprachdialog, Themenlicht und KI-Statusseite.
