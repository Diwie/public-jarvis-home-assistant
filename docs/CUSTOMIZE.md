# Anpassung

Die Haushaltsdaten liegen in **`/config/jarvis.json`**. Sie können entweder im
Browser über **Einstellungen > Geräte & Dienste > Diwie AI Broker >
Konfigurieren** oder manuell bearbeitet werden. Nach manuellen Änderungen Home
Assistant neu starten oder die Integration neu laden.

## Browser-Konfiguration

Beim Hinzufügen der Integration **Diwie AI Broker** im Browser wird zuerst
„Jarvis lokal einrichten“ mit Wetterentität und Einkaufsliste eingerichtet.
Alle weiteren Felder (Kalender, Kiosk, Sauger, Kühlschrank, Musik, Radio) sind
über **Konfigurieren** erreichbar. Die Formularwerte werden direkt in
`/config/jarvis.json` gespeichert; die Integration wird danach automatisch neu
geladen.

## Beispiel

Siehe [`config/jarvis.config.example.json`](../config/jarvis.config.example.json).

## Schlüssel

| Schlüssel | Bedeutung |
|---|---|
| `weather_entity` | Home-Assistant-`weather.*`-Entität für lokale Wetterfragen. Leer lassen, dann wird automatisch die erste verfügbare Wetterentität verwendet. |
| `shopping_todo_entity` | Home-Assistant-`todo.*`-Entität der Einkaufsliste (z. B. `todo.shopping_list`). |
| `calendar.family`, `calendar.school`, `calendar.choir`, `calendar.birthday`, `calendar.holiday`, `calendar.vacation`, `calendar.waste` | Listen vollständiger `calendar.*`-Entitäten für die jeweilige Kalendergruppe. Leere Gruppen melden, dass kein Kalender konfiguriert ist. |
| `calendar.extra` | Weitere `calendar.*`-Entitäten für die allgemeinen Kalenderfragen („Was steht heute an?“). |
| `kiosk.temperatures.kitchen/living/outside/garden` | Objekt mit `label` und `entity` (`sensor.*` mit Einheit °C). Die Schlüssel entsprechen den Kiosk-Intents. |
| `kiosk.fuel_stations` | Liste aus `{ "label": "...", "entity": "sensor.*" }` mit E10-Preisen (Einheit €). |
| `kiosk.warning_entities` | Liste von `binary_sensor.*`-Warnsensoren (`on` = aktive Warnung). |
| `kiosk.vacuum_name` | Sprechname des Saugers, z. B. `Rocki`; Standard `Staubsauger`. |
| `kiosk.vacuum_status_entity` | `sensor.*` mit Status wie `charging`, `cleaning`, `docked`, `paused`. |
| `kiosk.vacuum_water_entity` | `binary_sensor.*` für Wasserknappheit. |
| `kiosk.fridge_entity` | `binary_sensor.*` für die Kühlschranktür (`on` = offen). |
| `music.media_player` | Plexamp-`media_player.*`-Entität. |
| `music.playlists_script` | HA-Skript für Plex-Playlists (Rückgabe wie im Beispiel unten). |
| `radio.media_player` | Alexa-/Echo-`media_player.*`-Entität für TuneIn-Radio. |
| `radio.radio_name` | Sprechname im Radio-Feedback, z. B. `Alexa` oder `Küchen-Alexa`. |

## Einkaufsliste

Die Einkaufslisten-Intents sind in Python umgesetzt und nutzen die unter
`shopping_todo_entity` eingetragene `todo.*`-Entität. Die Satzmuster liegen in
`custom_sentences/de/jarvis_einkaufsliste.yaml` und werden von der Integration
automatisch nach `/config/custom_sentences/de/` kopiert. Ein `intents.yaml` wird
nicht mehr benötigt.

## Satzmuster und Räume

Die deutschen Satzmuster unter `/config/custom_sentences/de/` werden beim
Einrichten der Integration aus dem Paket kopiert und können danach frei
angepasst werden. Die Kiosk-Fragen heißen standardmäßig nach Küche, Wohnzimmer,
Stube, Gartenhaus, E10 und Rocki/Staubsauger; bei anderen Raum- oder Gerätenamen
die YAML-Datei `diwie_kiosk.yaml` und die Zuordnung in `kiosk.temperatures`
entsprechend ändern. Nach Änderungen an Satzmustern Home Assistant neu starten.

## Plex-Playlists

`music.playlists_script` muss in Home Assistant vorhanden sein und eine
Liste `playlists` aus Paaren `[media_content_id, titel]` zurückgeben. Beispiel
für eigene Anpassung in `scripts.yaml` (Bibliotheks-ID und Player ersetzen):

```yaml
jarvis_plex_playlists:
  alias: Jarvis Plex Playlists
  mode: parallel
  sequence:
    - action: media_player.browse_media
      target:
        entity_id: media_player.plexamp
      data:
        media_content_type: playlists
        media_content_id: plex://<bibliotheks-id>/all
      response_variable: result
    - variables:
        compact:
          playlists: >-
            {% set ns = namespace(items=[]) %}
            {% for item in result['media_player.plexamp']['children'] if item.can_play %}
              {% set ns.items = ns.items + [[item.media_content_id, item.title]] %}
            {% endfor %}
            {{ ns.items }}
    - stop: Playlist response
      response_variable: compact
```

## Broker-KI (optional)

Die Integration enthält den optionalen Assist-Agenten für einen eigenen
Diwie-AI-Broker. Der Broker ist **nicht** Teil dieses Pakets und wird nicht
automatisch aktiviert. Ohne Kopplung antworten alle lokalen Intents normal;
allgemeine Wissensfragen benötigen einen separat freigegebenen Broker.

## Grenzen

- Kein Cloud- oder Ollama-Fallback in der Integration.
- Keine Zugangsdaten oder Tokens im Paket.
- Dieses Paket enthält keine ESPHome-/Display-Firmware; das Demo-Video zeigt
  die optische Oberfläche.
