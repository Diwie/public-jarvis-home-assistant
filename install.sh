#!/usr/bin/env bash
set -euo pipefail

if ! command -v python3 >/dev/null 2>&1; then
  echo "FEHLER: python3 wird benötigt (im Home-Assistant-SSH-Add-on vorhanden)." >&2
  exit 1
fi

python3 - "$@" <<'PY'
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

DEFAULT_BASE = "https://git.diwie.eu/Diwie-Oeffentlich/public-jarvis-home-assistant/raw/branch/main"
DEFAULT_VERSION = "0.1.0"
MARKER = "# Jarvis public shopping intents"
ENTITY_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z0-9_]+$")


def fail(message):
    print("FEHLER:", message, file=sys.stderr)
    raise SystemExit(1)


def validate_entity(value, name):
    if not isinstance(value, str) or not ENTITY_RE.fullmatch(value.strip()):
        fail(f"{name} muss eine gültige Home-Assistant-Entität sein (z. B. todo.shopping_list), erhalten: {value!r}")


def validate_config(config):
    if not isinstance(config, dict):
        fail("jarvis.json muss ein JSON-Objekt sein.")
    validate_entity(config.get("shopping_todo_entity"), "shopping_todo_entity")
    calendar = config.get("calendar")
    if not isinstance(calendar, dict):
        fail("calendar muss ein Objekt sein.")
    for key in ("family", "school", "choir", "birthday", "holiday", "vacation", "waste", "extra"):
        value = calendar.get(key, [])
        if not isinstance(value, list) or any(not isinstance(item, str) or not ENTITY_RE.fullmatch(item) for item in value):
            fail(f"calendar.{key} muss eine Liste gültiger calendar.*-Entitäten sein.")
    kiosk = config.get("kiosk")
    if not isinstance(kiosk, dict):
        fail("kiosk muss ein Objekt sein.")
    music = config.get("music")
    if not isinstance(music, dict):
        fail("music muss ein Objekt sein.")
    if music.get("media_player"):
        validate_entity(music["media_player"], "music.media_player")
    if music.get("playlists_script"):
        validate_entity(music["playlists_script"], "music.playlists_script")
    radio = config.get("radio")
    if not isinstance(radio, dict):
        fail("radio muss ein Objekt sein.")
    if radio.get("media_player"):
        validate_entity(radio["media_player"], "radio.media_player")


def download(url, destination, timeout=60):
    print(f"Lade {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "jarvis-home-assistant-installer"})
    with urllib.request.urlopen(request, timeout=timeout) as response, open(destination, "wb") as target:
        shutil.copyfileobj(response, target)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Jarvis Home Assistant Installer",
        epilog="Beispiel: curl .../install.sh | bash -s -- --config /config/jarvis.json",
    )
    parser.add_argument("--config", help="Pfad zur ausgefüllten jarvis.json")
    parser.add_argument("--ha-config", default="/config", help="Home-Assistant-Konfigurationsordner (Standard /config)")
    parser.add_argument("--package", help="Lokales Release-ZIP statt Download")
    parser.add_argument("--version", default=DEFAULT_VERSION, help=f"Paketversion (Standard {DEFAULT_VERSION})")
    parser.add_argument("--base-url", default=DEFAULT_BASE, help="Basis-URL für Releases/Installer")
    parser.add_argument("--dry-run", action="store_true", help="Nur prüfen, nichts schreiben")
    parser.add_argument("--force-intents", action="store_true", help="Bestehende intents.yaml überschreiben")
    return parser.parse_args()


def main():
    args = parse_args()
    ha_config = Path(args.ha_config).expanduser().resolve()
    if not ha_config.is_dir():
        fail(f"Home-Assistant-Konfigurationsordner nicht gefunden: {ha_config}")

    config_path = Path(args.config).expanduser().resolve() if args.config else ha_config / "jarvis.json"
    if not config_path.is_file():
        fail(
            f"Konfigurationsdatei fehlt: {config_path}\n"
            f"Vorlage herunterladen:\n"
            f"  curl -fsSLO {args.base_url}/config/jarvis.config.example.json\n"
            f"  cp jarvis.config.example.json /config/jarvis.json\n"
            f"  nano /config/jarvis.json"
        )
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        fail(f"jarvis.json konnte nicht gelesen werden: {exc}")
    validate_config(config)

    package_name = f"jarvis-home-assistant-{args.version}.zip"
    package_url = args.base_url.rstrip("/") + "/dist/" + package_name
    checksum_url = args.base_url.rstrip("/") + "/dist/SHA256SUMS"

    print("Jarvis Home Assistant Installer")
    print(f"  Konfiguration: {ha_config}")
    print(f"  Version: {args.version}")
    if args.dry_run:
        print("Dry-Run: keine Dateien verändert.")
        return

    with tempfile.TemporaryDirectory(prefix="jarvis-install-") as temp_name:
        temp = Path(temp_name)
        zip_path = Path(args.package).expanduser().resolve() if args.package else temp / package_name
        if args.package:
            if not zip_path.is_file():
                fail(f"Lokales Paket nicht gefunden: {zip_path}")
            print(f"Verwende lokales Paket: {zip_path}")
        else:
            checksum_path = temp / "SHA256SUMS"
            download(checksum_url, checksum_path)
            expected = None
            for line in checksum_path.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) >= 2 and parts[-1].lstrip("*") == package_name:
                    expected = parts[0].lower()
                    break
            if not expected:
                fail(f"Keine Prüfsumme für {package_name} in SHA256SUMS gefunden.")
            download(package_url, zip_path)
            actual = sha256(zip_path)
            if actual != expected:
                fail(f"SHA256-Prüfsumme stimmt nicht: erwartet {expected}, erhalten {actual}")
            print(f"  SHA256 OK: {actual}")

        extract_dir = temp / "package"
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(extract_dir)

        integration_src = extract_dir / "custom_components" / "diwie_ai_broker"
        sentences_src = extract_dir / "custom_sentences" / "de"
        intents_src = extract_dir / "intents.yaml"
        if not integration_src.is_dir() or not sentences_src.is_dir() or not intents_src.is_file():
            fail("Paket ist unvollständig (custom_components/diwie_ai_broker, custom_sentences/de, intents.yaml fehlen).")

        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = ha_config / f"jarvis-backup-{timestamp}"
        backed_up = False
        for relative in ("custom_components/diwie_ai_broker", "custom_sentences/de", "intents.yaml", "jarvis.json"):
            source = ha_config / relative
            if source.exists():
                destination = backup / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                if source.is_dir():
                    shutil.copytree(source, destination)
                else:
                    shutil.copy2(source, destination)
                backed_up = True
        if backed_up:
            print(f"  Sicherung: {backup}")
        else:
            print("  Sicherung: keine bestehenden Dateien vorhanden")

        integration_dst = ha_config / "custom_components" / "diwie_ai_broker"
        if integration_dst.exists():
            shutil.rmtree(integration_dst)
        integration_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(integration_src, integration_dst)

        sentences_dst = ha_config / "custom_sentences" / "de"
        sentences_dst.mkdir(parents=True, exist_ok=True)
        for sentence_file in sentences_src.glob("*.yaml"):
            shutil.copy2(sentence_file, sentences_dst / sentence_file.name)

        intents_text = intents_src.read_text(encoding="utf-8")
        if "@@SHOPPING_TODO_ENTITY@@" not in intents_text:
            fail("Paket-Template intents.yaml enthält keinen Shopping-Platzhalter.")
        intents_text = intents_text.replace("@@SHOPPING_TODO_ENTITY@@", config["shopping_todo_entity"].strip())
        intents_target = ha_config / "intents.yaml"
        existing_intents = intents_target.read_text(encoding="utf-8") if intents_target.is_file() else ""
        if existing_intents and MARKER not in existing_intents and not args.force_intents:
            conflict = ha_config / "intents.jarvis.yaml"
            conflict.write_text(intents_text, encoding="utf-8")
            print(f"  WARNUNG: bestehende {intents_target} bleibt erhalten; Jarvis-Intents nach {conflict} geschrieben.")
        else:
            intents_target.write_text(intents_text, encoding="utf-8")

        target_config = ha_config / "jarvis.json"
        if config_path != target_config:
            target_config.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        result = subprocess.run([sys.executable, "-m", "compileall", "-q", str(integration_dst)], capture_output=True, text=True)
        if result.returncode != 0:
            fail("Python-Prüfung der installierten Integration fehlgeschlagen:\n" + result.stderr)
        print("  Installation abgeschlossen.")

    configuration = ha_config / "configuration.yaml"
    configuration_text = configuration.read_text(encoding="utf-8") if configuration.is_file() else ""
    print("\nNächste Schritte:")
    if "diwie_ai_broker:" not in configuration_text or "intent_script:" not in configuration_text:
        print("  In /config/configuration.yaml ergänzen/zusammenführen:")
        print("    diwie_ai_broker:")
        print("      weather_entity: weather.forecast_home")
        print("    intent_script: !include intents.yaml")
    else:
        print("  /config/configuration.yaml enthält bereits diwie_ai_broker und intent_script.")
    print("  Danach Home Assistant neu starten.")
    print("  Hinweis: Bei einer bestehenden intents.yaml die Jarvis-Handler ggf. zusammenführen.")
    print("  Der Broker ist optional und wird nicht automatisch aktiviert.")


if __name__ == "__main__":
    main()
PY
