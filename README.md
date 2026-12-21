# ESPHome Weather Dashboard — Seeed reTerminal E1002 (e-Paper)

![Dashboard im Dezember](docs/screenshot-dezember.webp)

ESPHome-Konfiguration für das [Seeed Studio reTerminal E1002](https://wiki.seeedstudio.com/reTerminal_E_Series_Introduction/)
(ESP32-S3, Farb-ePaper-Display). Zeigt ein kompaktes Wetter-Dashboard auf
Basis von Home-Assistant-Sensoren (Open-Meteo) an und läuft dank Deep Sleep
voraussichtlich mehrere Wochen bis Monate auf einem Akku. Messwerte dazu
stehen noch aus, siehe Abschnitt "Akkulaufzeit".

## Funktionen

- Aktuelle Temperatur, Tages-Min/Max, Niederschlagssumme & -wahrscheinlichkeit
  (12 h-Balkendiagramm) aus Home-Assistant-Sensoren (Open-Meteo-Integration)
- Wetter-Icon passend zur HA-Wetterbedingung (17 Icons, `images_optimized/`
  als eingebettete, vorkomprimierte RGB565-Assets)
- Datum über eine PCF8563-RTC (bleibt im Deep Sleep genau)
- Lokale Temperatur/Luftfeuchtigkeit zusätzlich per Onboard-SHT4x-Sensor
- Batteriestand per ADC mit Kalibrierkurve, auf dem Display angezeigt
  (Symbol + Prozent, rot unter battery_warn_pct)
- Deep Sleep: 90 s wach (Refresh dauert 25–40 s bei Farb-ePaper),
  15 min Schlaf tagsüber / 60 min nachts; KEY0 weckt das Gerät jederzeit
  manuell und erzwingt einen Redraw, KEY2 löst einen manuellen Redraw aus
- Fallback-/Fehleranzeige, wenn nach 20 s kein vollständiger HA-Datensatz
  eintrifft. Sonst bleibt bei WLAN-/HA-Ausfall einfach das letzte Bild
  stehen (e-Paper hält sein Bild ohne Strom). Dauert der Ausfall länger
  als stale_hours (Default 3h), zeichnet das Gerät einmalig einen
  "Daten veraltet"-Hinweis auf das letzte bekannte Dashboard
- WLAN mit `fast_connect: true`: verbindet direkt mit dem zuletzt
  erfolgreichen Access Point statt alle sichtbaren APs zu scannen,
  dadurch ein kürzeres Wachfenster bei kurzem run_duration
- Wartungsmodus per Taste: verhindert Deep Sleep, damit OTA-Updates
  zuverlässig funktionieren
- Debounce/Snapshot-Logik, damit das Display nur bei tatsächlich
  geänderten Werten neu gezeichnet wird (schont das e-Paper)

## Hardware

- Seeed Studio reTerminal E1002 (ESP32-S3, Farb-ePaper)

### Tastenbelegung

| Taste | GPIO | Funktion |
|---|---|---|
| KEY0 (rechts, grün) | GPIO3 | Weckt das Gerät aus dem Deep Sleep (ext1-Wakeup) und erzwingt einen Redraw |
| KEY1 (Mitte) | GPIO4 | Wartungsmodus umschalten (sperrt Deep Sleep für sichere OTA-Updates) |
| KEY2 (links) | GPIO5 | Manueller Redraw im laufenden Betrieb |

## Home Assistant einrichten

Die YAML erwartet 8 Entitäten. 4 stammen direkt aus der
[Open-Meteo-Advanced-Integration](https://github.com/m-l/ha-open-meteo-advanced)
(über HACS installierbar: Repository hinzufügen, Kategorie „Integration“,
danach als config-flow-Integration mit Koordinaten/Modell einrichten).
Die übrigen 4 `reterminal_*`-Sensoren erzeugt das mitgelieferte Package
`homeassistant/reterminal_weather.yaml`.

| Entity | Quelle | Typ / Format |
|---|---|---|
| `weather.open_meteo_advanced_weather` | Open-Meteo Advanced | `weather`-Entity, liefert die stündliche Vorhersage für das Package |
| `sensor.open_meteo_advanced_temperature_current` | Open-Meteo Advanced | float, °C |
| `sensor.open_meteo_advanced_temperature_max_daily` | Open-Meteo Advanced | float, °C |
| `sensor.open_meteo_advanced_temperature_min_daily` | Open-Meteo Advanced | float, °C |
| `sensor.reterminal_niederschlagssumme_12h` | Package | float, mm |
| `sensor.reterminal_niederschlagswahrscheinlichkeit_max_12h` | Package | float, % |
| `sensor.reterminal_niederschlagswahrscheinlichkeit_balken` | Package | State: CSV mit genau 12 Ganzzahlen 0–100 (z. B. `"0,5,10,..."`), mit Nullen aufgefüllt falls die Vorhersage kürzer ist. Attribut `start_hour`: Ganzzahl 0–23 |
| `sensor.reterminal_regenschirm_noetig` | Package | State exakt `"ja"` oder `"nein"` (Schwelle: max. Niederschlagswahrscheinlichkeit > 30 % in den nächsten 12 h) |

Hinweis: Die Startstunde selbst wird nicht als eigener Sensor geführt,
sondern aus dem Attribut `start_hour` von
`sensor.reterminal_niederschlagswahrscheinlichkeit_balken` gelesen.

Einbindung des Packages in `configuration.yaml`:

1. `homeassistant/reterminal_weather.yaml` aus diesem Repo nach
   `/config/packages/reterminal_weather.yaml` kopieren (der Pfad im
   `!include` unten ist relativ zu `/config`).
2. In `configuration.yaml` eintragen:

```yaml
homeassistant:
  packages:
    reterminal_weather: !include packages/reterminal_weather.yaml
```

> **Wichtig:** Wer die `reterminal_*`-Sensoren bereits selbst definiert
> hat (z. B. über ein eigenes Template), bindet dieses Package **nicht
> zusätzlich** ein. Doppelte `unique_id`s führen zu Entitäten mit
> `_2`-Suffix, und die ESPHome-YAML liest dann die falschen (leeren)
> Sensoren.

## Setup

1. `secrets.yaml.example` nach `secrets.yaml` kopieren und ausfüllen
   (WLAN-Zugangsdaten, API-Verschlüsselungskey).
2. Ort und HA-Entity-IDs im `substitutions:`-Block oben in der YAML
   anpassen (falls abweichend von deinem Setup).
3. Mit dem ESPHome Device Builder / `esphome run esphome-reterminal-e1002.yaml`
   flashen (min. ESPHome 2026.11.2 nötig).

Eine bebilderte Schritt-für-Schritt-Anleitung zur kompletten Einrichtung (Open-Meteo Advanced, HA-Package, Upload der Dateien über den ESPHome Device Builder, Flash und Fehlersuche bei fehlendem Redraw) steht unter
[`docs/einrichtung-schritt-fuer-schritt.md`](docs/einrichtung-schritt-fuer-schritt.md).

## Galerie

Renderings des Dashboards mit unterschiedlichen Wetterlagen, Jahreszeiten
und Akkuständen (zeigt u. a. die rote Akku-Warnung unter `battery_warn_pct`
und den "Stand"-Zeitstempel). Das sind Nachbauten der Display-Lambda, keine
Fotos vom Gerät. Ein echtes Foto fehlt noch:

| | |
|---|---|
| ![Dezember, leichter Regen](docs/screenshot-dezember.webp) | ![Juni, sonnig](docs/screenshot-juni.webp) |
| ![Januar, Schnee, Akku niedrig](docs/screenshot-januar.webp) | ![Oktober, Schauer](docs/screenshot-oktober.webp) |

## Akkulaufzeit

Mit Deep Sleep (90 s wach, 15 min Schlaf tagsüber, 60 min nachts
zwischen 23 und 6 Uhr, per Substitutions anpassbar) hält das Gerät
voraussichtlich mehrere Wochen bis Monate auf einem Akku durch,
abhängig von WLAN-Signalqualität und Redraw-Häufigkeit.

- Akku: fest verbaut, nicht frei wählbar. Verbaut ist der von Seeed
  gelieferte 2000-mAh-Akku ([Seeed-Produktseite](https://www.seeedstudio.com/reTerminal-E1002-p-6552.html),
  [Getting-Started-Guide](https://wiki.seeedstudio.com/getting_started_with_reterminal_e1002/)).
  Seeed selbst gibt damit "bis zu 3 Monate" pro Ladung an. Das gilt für
  Seeeds eigene Firmware, nicht für dieses Dashboard.

## Projektstruktur

```
.
├── esphome-reterminal-e1002.yaml   # Haupt-Konfiguration
├── secrets.yaml.example            # Vorlage für secrets.yaml
├── homeassistant/
│   └── reterminal_weather.yaml     # HA-Package: reterminal_*-Sensoren
├── images/                         # Original-Wettericons (KI-generiert)
│   └── LICENSE
├── images_optimized/               # Komprimierte Icons (von der YAML genutzt)
├── tools/
│   └── optimize_icons.py           # Icon-Pipeline (images/ -> images_optimized/)
├── docs/
│   ├── screenshot-*.webp           # Dashboard-Renderings (Galerie, siehe oben)
│   ├── einrichtung-schritt-fuer-schritt.md  # Bebilderte Setup-Anleitung
│   └── installation-screenshots/   # Screenshots zur Anleitung
└── .github/
    ├── workflows/
    │   ├── esphome.yml             # CI: esphome config + compile
    │   └── ha-package.yml          # CI: HA-Package YAML/Jinja-Syntax
    └── dependabot.yml
```

## Icons

Die Wetter-Icons (`images/`, `images_optimized/`) sind mit ChatGPT erzeugt
und vom Repo-Inhaber unter CC0 1.0 freigegeben: [`images/LICENSE`](images/LICENSE).

### Icon-Pipeline

`tools/optimize_icons.py` erzeugt `images_optimized/*.png` aus den
Originalen in `images/` (Downscale auf 150x150 + Palette-Quantisierung
mit erhaltener Transparenz). ESPHome wandelt den Alphakanal beim
Kompilieren selbst ins RGB565-Chroma-Key-Format um. Das Skript spart
nur Checkout-/Build-Zeit durch kleinere Dateien (hier: ~3,9 MB auf
~48 KB). Das Ergebnis ist nicht byte-identisch mit den bisherigen
Dateien, aber strukturell und visuell gleichwertig.

```bash
pip install Pillow
python3 tools/optimize_icons.py
```

## CI

Zwei GitHub-Actions-Workflows:

- `.github/workflows/esphome.yml`: `esphome config` + `esphome compile` bei
  Änderungen an der Haupt-YAML, `secrets.yaml.example` oder
  `images_optimized/**`. Lädt die kompilierte Firmware
  (`firmware.factory.bin`, `firmware.ota.bin`, `firmware.elf`) 14 Tage lang
  als Artefakt hoch.
- `.github/workflows/ha-package.yml`: YAML- und Jinja-Syntaxcheck des
  HA-Packages bei Änderungen unter `homeassistant/**` (keine echte
  Home-Assistant-Instanz verfügbar, prüft nur Syntax, nicht Laufzeitlogik).

Dependabot hält die Actions-Versionen aktuell (`.github/dependabot.yml`).

## Hinweise

- `secrets.yaml` wird bewusst nicht mitgeliefert (siehe `.gitignore`).
- Die Konfiguration ist stark kommentiert (auf Deutsch). Architektur-
  Entscheidungen (Snapshot/Staged-Werte, Debounce, Sleep-Timing) stehen
  direkt im YAML.
