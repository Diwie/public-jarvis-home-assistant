<p align="center">
  <img src="docs/assets/jarvis-eye.png" alt="Jarvis Auge – Projektlogo" width="180">
</p>

# Jarvis Home Assistant

Ein lokaler, deutschsprachiger Familien-Sprachassistent auf Basis von Home
Assistant Assist. Dieses öffentliche Projekt stellt eine schlanke
Installationsdistribution bereit: Marketplace-fähige Integration,
Konfigurationsvorlage, optionaler SSH-Installer und Demo-Video – ohne das
vollständige interne Entwicklungs-Repository mit Firmware-Quellen, Tests oder
privaten Dateien.

**Projektseiten:** [GitHub](https://github.com/Diwie/public-jarvis-home-assistant) ·
[Gitea-Spiegel](https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant)

## Demo

[![Jarvis Display Demo](docs/assets/demo-frame.jpg)](media/jarvis-display-demo-2026-12-28.mp4)

<video controls width="100%" src="media/jarvis-display-demo-2026-12-28.mp4"></video>

[Demo-Video ansehen oder herunterladen: `jarvis-display-demo-2026-12-28.mp4`](media/jarvis-display-demo-2026-12-28.mp4)

## Funktionen

- Lokale Intents für Uhrzeit, Datum, Feiertage, Wetter, Regen, Kalender,
  Einkaufsliste, Gedächtnis, Kiosk-Fragen, Plex-Musik und Radio.
- Einkaufsliste, Kalender, Temperatur-/Tankstellen-/Warnsensoren,
  Saugerstatus, Kühlschranktür, Musik- und Radio-Player werden im Browser
  konfiguriert und in `/config/jarvis.json` gespeichert.
- Die Integration bringt ihre deutschen Satzmuster selbst mit und kopiert sie
  beim Einrichten nach `/config/custom_sentences/de/`.
- Optionaler Anschluss an einen eigenen Diwie AI Broker für allgemeine
  Wissens-/Übersetzungsfragen und explizite Websuche; kein automatischer
  Cloud- oder Ollama-Fallback.

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Diwie&repository=public-jarvis-home-assistant&category=integration)

## Installation im Browser (Home Assistant Marketplace)

Voraussetzung: Home Assistant 2026.11 oder neuer mit dem eingebauten
**Marketplace** und einer GitHub-Verbindung in Home Assistant. Der Button oben
öffnet das Repository direkt im Marketplace; falls es noch nicht als
Custom Repository bekannt ist, wird es dort mit Kategorie **Integration** zum
Hinzufügen angeboten.

1. **Einstellungen > Marketplace** öffnen.
2. Oben rechts **Add from link** wählen und
   `https://github.com/Diwie/public-jarvis-home-assistant` eintragen
   (Typ **Integration**, falls gefragt).
3. Das Repository öffnen und **Install** wählen.
4. Der Einrichtungsdialog öffnet sich:
   - **Jarvis lokal einrichten (ohne Broker)** wählen,
   - Wetterentität und Einkaufsliste auswählen und bestätigen.
5. Nach der Installation **Home Assistant neu starten**, damit die neuen
   Satzmuster geladen werden.
6. Unter **Einstellungen > Geräte & Dienste > Diwie AI Broker > Konfigurieren**
   alle weiteren Entitäten (Kalender, Kiosk, Staubsauger, Kühlschrank, Musik,
   Radio) bequem im Browser zuweisen.

Der Diwie AI Broker ist optional und wird nicht automatisch aktiviert.

## Alternative: Installation per SSH/Webterminal

Im Home-Assistant-Add-on **Advanced SSH & Web Terminal** (oder per SSH) mit
`python3`:

```bash
curl -fsSL https://raw.githubusercontent.com/Diwie/public-jarvis-home-assistant/v0.3.1/config/jarvis.config.example.json -o /config/jarvis.json
nano /config/jarvis.json
curl -fsSL https://raw.githubusercontent.com/Diwie/public-jarvis-home-assistant/v0.3.1/install.sh | bash -s -- --config /config/jarvis.json
```

Danach Home Assistant neu starten. Der Installer prüft die SHA256-Summe, sichert
bestehende Dateien und installiert Integration, Satzmuster und `jarvis.json`.
Bei Verwendung des Gitea-Spiegels die Gitea-Raw-URL als `--base-url` übergeben:

`https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main`

Details: [Installation](docs/INSTALL.md) · [Anpassung](docs/CUSTOMIZE.md).

## Geräte im Browser flashen (ESP Web Tools)

Jarvis Display (ESP32-4848S040) und Jarvis Voice (M5Stack Atom VoiceS3R) können
über eine HTTPS-Seite direkt per USB im Browser geflasht werden:

**[Jarvis Geräte-Flasher öffnen](https://diwie.github.io/public-jarvis-home-assistant/flasher/)**

Details, Fallback-WLAN-Zugänge und verwendete generische Entitäten stehen in
[`docs/FLASHER.md`](docs/FLASHER.md).
<!-- ha-marketplace:exclude-end -->

## Anpassung

Alle Haushalts-Entitäten werden in `/config/jarvis.json` gespeichert und können
über den Browser-Dialog **Konfigurieren** bearbeitet werden. Die Schlüssel und
Beispiele stehen in [`docs/CUSTOMIZE.md`](docs/CUSTOMIZE.md) und
[`config/jarvis.config.example.json`](config/jarvis.config.example.json).

## Lizenz und Namensnennung

Copyright © 2026 **Diwie / Steve Jüstel**.

Die Weitergabe und Bearbeitung ist unter der **Apache License 2.0**
(`LICENSE`) erlaubt. **Namensnennung ist erforderlich:** Bei jeder
Weitergabe, Veröffentlichung oder Bearbeitung müssen Copyright-Hinweis,
`NOTICE` und die sichtbare Angabe **„Diwie / Steve Jüstel“** erhalten bleiben;
bearbeitete Fassungen sind als bearbeitet zu kennzeichnen. Details stehen in
[`NOTICE`](NOTICE).

## English summary

Public distribution of the Jarvis Home Assistant assistant. Install it in the
Home Assistant 2026.11+ **Marketplace** from the GitHub repository link above,
then configure weather, shopping list and other entities in the browser.
Custom German sentences are deployed automatically; an optional Diwie AI Broker
can be connected separately without automatic cloud/other model fallback.
Licensed under Apache-2.0 with required attribution **“Diwie / Steve Jüstel”**
(see `NOTICE`).
