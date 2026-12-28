# Installation

## Voraussetzungen

- Home Assistant (getestet mit Home Assistant Core 2026.x / Assist)
- SSH-Zugang auf den Home-Assistant-Host oder Advanced SSH & Web Terminal
- `python3` im SSH-Add-on/Container (ist im offiziellen SSH-Add-on vorhanden)

Die Installation kopiert nur die Jarvis-Laufzeitdateien in `/config` und
erstellt vorher eine Sicherung. Bestehende Home-Assistant-Konfigurationen werden
nicht automatisch überschrieben; `configuration.yaml` wird nicht verändert.

## 1. Konfiguration vorbereiten

```bash
curl -fsSLO https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main/config/jarvis.config.example.json
cp jarvis.config.example.json /config/jarvis.json
nano /config/jarvis.json
```

In `/config/jarvis.json` alle Entitäten an die eigene Home-Assistant-Instanz
anpassen. Die Schlüssel und Beispiele sind in
[`docs/CUSTOMIZE.md`](CUSTOMIZE.md) beschrieben.

## 2. Installieren

```bash
curl -fsSL https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main/install.sh | bash -s -- --config /config/jarvis.json
```

Alternativ mit heruntergeladenem Installer:

```bash
curl -fsSL https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main/install.sh -o /tmp/jarvis-install.sh
bash /tmp/jarvis-install.sh --config /config/jarvis.json
```

Der Installer:

- lädt das versionierte Paket `jarvis-home-assistant-0.1.0.zip` und prüft die
  SHA256-Prüfsumme,
- sichert bestehende Dateien nach `/config/jarvis-backup-<zeitstempel>/`,
- installiert die Integration nach
  `/config/custom_components/diwie_ai_broker/`,
- kopiert die deutschen Satzmuster nach `/config/custom_sentences/de/`,
- erzeugt `/config/intents.yaml` aus dem Template mit der Einkaufslisten-Entität,
- kopiert die Konfiguration nach `/config/jarvis.json`,
- prüft die Python-Dateien mit `compileall`.

Optionen: `--dry-run`, `--package <zip>`, `--ha-config <pfad>`,
`--version <version>`, `--base-url <url>`, `--force-intents`.

## 3. `configuration.yaml` ergänzen

In `/config/configuration.yaml` müssen die Jarvis-Intents geladen werden.
Wenn die Einträge noch fehlen, diese Zeilen ergänzen (bestehende `intent_script`-
 oder `diwie_ai_broker`-Einträge zusammenführen):

```yaml
diwie_ai_broker:
  weather_entity: weather.forecast_home
intent_script: !include intents.yaml
```

Wenn bereits eine andere `intents.yaml` genutzt wird, legt der Installer die
Jarvis-Datei als `/config/intents.jarvis.yaml` ab und weist darauf hin, die
Shopping-Intents manuell zusammenzuführen.

## 4. Home Assistant neu starten

Nach dem Neustart die Assist-Pipeline prüfen (bevorzugt lokale Intents). Die
Integration ist **optional**: Ohne eingetragenen Diwie-AI-Broker funktionieren
alle lokalen Intents; der Broker wird separat in Home Assistant gekoppelt.

## Deinstallation / Rückfall

Die Sicherung `/config/jarvis-backup-<zeitstempel>/` enthält die vorherigen
Dateien. Für einen Rückfall `custom_components/diwie_ai_broker`,
`custom_sentences/de`, `intents.yaml` und `jarvis.json` aus dieser Sicherung
zurückkopieren und Home Assistant neu starten.

## Demo-Video

[`media/jarvis-display-demo-2026-12-28.mp4`](../media/jarvis-display-demo-2026-12-28.mp4)
zeigt das Jarvis-Display mit Sprachdialog, Themenlicht und KI-Statusseite.
