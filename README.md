# Jarvis Home Assistant

Ein lokaler, deutschsprachiger Familien-Sprachassistent auf Basis von Home
Assistant Assist. Dieses öffentliche Projekt stellt eine **fertige
Installationsdistribution** bereit: Installer, Konfigurationsvorlage,
Laufzeitpaket und Demo-Video – kein vollständiges Entwicklungs-Repository mit
Firmware-Quellen oder internen Dateien.

## Demo

<video controls width="100%" src="media/jarvis-display-demo-2026-12-28.mp4"></video>

[Demo-Video ansehen oder herunterladen: `jarvis-display-demo-2026-12-28.mp4`](media/jarvis-display-demo-2026-12-28.mp4)

## Funktionen

- Lokale Intents für Uhrzeit, Datum, Feiertage, Wetter, Regen, Kalender,
  Einkaufsliste, Gedächtnis, Kiosk-Fragen, Plex-Musik und Radio.
- Plex-Playlists mit kurzem Cache, Sprechpausen und konfigurierbarem Rocki-Staubsauger
  (Status/Wasserknappheit).
- Optionaler Anschluss an einen eigenen Diwie AI Broker für allgemeine
  Wissens-/Übersetzungsfragen und explizite Websuche; kein automatischer
  Cloud- oder Ollama-Fallback.
- Anpassbare Entitäten über `/config/jarvis.json`.

## Schnellinstallation (Home Assistant SSH)

Voraussetzungen: Home Assistant, SSH-Zugang (z. B. Advanced SSH & Web Terminal)
mit `python3`.

```bash
curl -fsSLO https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main/config/jarvis.config.example.json
cp jarvis.config.example.json /config/jarvis.json
nano /config/jarvis.json
curl -fsSL https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main/install.sh | bash -s -- --config /config/jarvis.json
```

Der Installer lädt das geprüfte Release-ZIP, sichert bestehende Dateien,
installiert die Integration und Satzmuster und erzeugt `intents.yaml`.
Anschließend in `/config/configuration.yaml` ergänzen:

```yaml
diwie_ai_broker:
  weather_entity: weather.forecast_home
intent_script: !include intents.yaml
```

Danach Home Assistant neu starten. Details:
[Installation](docs/INSTALL.md) · [Anpassung](docs/CUSTOMIZE.md).

## Anpassung

Alle Haushalts-Entitäten werden in `/config/jarvis.json` konfiguriert:
Einkaufsliste, Kalendergruppen, Temperatursensoren, Tankstellen, Warnsensoren,
Rocki-Status/Wasser, Kühlschranktür, Plex-Player/Playlist-Skript und Radio-Player.
Siehe [CUSTOMIZE.md](docs/CUSTOMIZE.md).

## Lizenz und Namensnennung

Copyright © 2026 **Diwie / Steve Jüstel**.

Die Weitergabe und Bearbeitung ist unter der **Apache License 2.0**
(`LICENSE`) erlaubt. **Namensnennung ist erforderlich:** Bei jeder
Weitergabe, Veröffentlichung oder Bearbeitung müssen Copyright-Hinweis,
`NOTICE` und die sichtbare Angabe **„Diwie / Steve Jüstel“** erhalten bleiben;
bearbeitete Fassungen sind als bearbeitet zu kennzeichnen. Details stehen in
[`NOTICE`](NOTICE).

## English summary

Public distribution of the Jarvis Home Assistant assistant: installer,
versioned runtime package, configurable entity map (`/config/jarvis.json`) and
demo video. Local intents work offline; the Diwie AI Broker is optional and
never automatically falls back to cloud/other model routes. Licensed under
Apache-2.0 with required attribution **“Diwie / Steve Jüstel”** (see `NOTICE`).
