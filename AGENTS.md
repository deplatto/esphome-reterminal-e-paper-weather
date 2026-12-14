# AGENTS.md

Anweisungen für KI-Agenten (Claude Code o. ä.), die in diesem Repo arbeiten.
Projekt: ESPHome-Wetter-Dashboard für das Seeed reTerminal E1002 (ESP32-S3,
7,5" Farb-ePaper), Daten kommen aus Home Assistant (Open-Meteo).

## Sprache

- Kommentare in der YAML, README und Commit-Nachrichten: Deutsch.
- Entity-IDs, Substitution-Namen und IDs im Code: wie bisher (gemischt, aber konsistent mit der Umgebung).
- Keine typischen KI-Floskeln in Doku und Kommentaren.

## Repo-Struktur

| Pfad | Zweck |
|---|---|
| `esphome-reterminal-e1002.yaml` | Haupt-Konfiguration (Firmware, Display-Lambda, Scripts) |
| `homeassistant/reterminal_weather.yaml` | HA-Package, erzeugt die `reterminal_*`-Sensoren |
| `secrets.yaml.example` | Vorlage; echte `secrets.yaml` ist gitignored |
| `images/` | Original-Icons (KI-generiert, CC0), nicht von der YAML genutzt |
| `images_optimized/` | 150x150 Icons, die ESPHome einbettet |
| `tools/optimize_icons.py` | erzeugt `images_optimized/` aus `images/` |
| `.github/workflows/esphome.yml` | CI: `esphome config` + `esphome compile` |

## Regeln

- **Nie `secrets.yaml` anlegen, lesen oder committen.** Für Tests nur die Dummy-Werte aus dem CI-Workflow verwenden.
- **ESPHome-Version** ist auf `2026.11.2` gepinnt (`min_version` in der YAML und `pip install` im Workflow). Beides immer gemeinsam ändern.
- **Icons:** Neue Icons zuerst nach `images/` legen, dann `python3 tools/optimize_icons.py` ausführen. `images_optimized/` nie von Hand bearbeiten. Zielgröße 150x150 muss zu `resize:` in der YAML passen.
- **Entity-IDs** nur im `substitutions:`-Block der YAML ändern, nirgends sonst hartkodieren. Ändert sich eine ID, README-Tabelle und HA-Package mit anpassen.
- **Das HA-Package** ist produktiv im Einsatz. Änderungen daran klein halten und im README unter „Home Assistant einrichten“ nachziehen.
- Änderungen an Sleep-Zeiten, Schwellen und Ort laufen über Substitutions, nicht über Literale im Code.

## Architektur, die man nicht versehentlich kaputt macht

- **Deep Sleep:** 90 s wach, danach 15 min (tags) bzw. 60 min (nachts 23–6 Uhr). Der Aufruf von `deep_sleep.enter` steht nur im Script `enter_sleep`. Nicht an weiteren Stellen duplizieren.
- **Staged/Snapshot/Hash:** `refresh_cycle` schreibt `staged_*` und bildet einen FNV-1a-Hash. `run_refresh_job` zeichnet und übernimmt `snapshot_*`. Das Display liest nur `snapshot_*`, nie live aus HA oder der RTC, damit Hash und Bild übereinstimmen. Die lokale Stunde gehört bewusst nicht in den Hash.
- **`panel_confirmed = false`** erzwingt einen Redraw (z. B. nach Wakeup per KEY0). Persistente Globals (`restore_value: true`) müssen den Deep Sleep überstehen.
- **Stale-Logik:** Nach `stale_hours` ohne Refresh wird einmalig mit „Daten veraltet“ neu gezeichnet (`stale_redraw_done`). Der 20-s-Timeout in `on_boot` darf einen laufenden Refresh nicht unterbrechen (`refresh_in_progress`).
- **Wartungsmodus** (KEY1) sperrt den Deep Sleep für OTA. Nicht entfernen.
- **Precip-Balken:** Der Sensor liefert genau 12 Ganzzahlen (0–100) als CSV, das Attribut `start_hour` liegt in 0–23. Die YAML validiert streng. Package und YAML müssen beim Format synchron bleiben.

## Prüfen vor jedem Commit

```powershell
pip install esphome==2026.11.2
```

Mit einer temporären Dummy-`secrets.yaml` (Werte wie im Workflow, nicht committen):

```powershell
esphome config esphome-reterminal-e1002.yaml
esphome compile esphome-reterminal-e1002.yaml
```

Die CI läuft nur bei Änderungen an der Haupt-YAML, `secrets.yaml.example`, `images_optimized/**` und am Workflow selbst. Bei Änderungen an `homeassistant/` oder `tools/` also lokal prüfen.

## Bekannte offene Punkte

- `start_hour` im HA-Package nutzt vermutlich UTC statt Ortszeit (`as_local(...)` fehlt).
- Package hat keinen Schutz für leere Forecasts und kein `availability:`.
- Header-Kommentar der YAML erwähnt SD-Karte und Mikrofon, die nicht konfiguriert sind. Package-Header sagt „5 Sensoren“, es sind 4.
- Screenshot (`docs/screenshot.jpg`), Akkukapazität und Laufzeit fehlen im README (`<TODO>`).
- WLAN ohne `fast_connect` und statische IP, das Wachfenster ist dadurch länger als nötig.

## Stil

- Änderungen klein und fokussiert, keine unnötigen Umformatierungen der 1.500-Zeilen-YAML.
- Neue Logik mit kurzem deutschem Kommentar zur Begründung (das „Warum“), so wie im bestehenden Code.
- Keine neuen Abhängigkeiten ohne Rücksprache.
