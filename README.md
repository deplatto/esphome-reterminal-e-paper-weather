# ESPHome Weather Dashboard — Seeed reTerminal E1002 (e-Paper)

ESPHome-Konfiguration für das [Seeed Studio reTerminal E1002](https://wiki.seeedstudio.com/reTerminal_E_Series_Introduction/)
(ESP32-S3, Farb-ePaper-Display). Zeigt ein kompaktes Wetter-Dashboard auf
Basis von Home-Assistant-Sensoren (Open-Meteo) an und läuft dank Deep Sleep
monatelang auf einem Akku.

## Funktionen

- Aktuelle Temperatur, Tages-Min/Max, Niederschlagssumme & -wahrscheinlichkeit
  (12 h-Balkendiagramm) aus Home-Assistant-Sensoren (Open-Meteo-Integration)
- Wetter-Icon passend zur HA-Wetterbedingung (17 Icons, `images_optimized/`
  als eingebettete, vorkomprimierte RGB565-Assets)
- Datum/Uhrzeit über eine PCF8563-RTC (bleibt im Deep Sleep genau)
- Lokale Temperatur/Luftfeuchtigkeit zusätzlich per Onboard-SHT4x-Sensor
- Batteriestand per ADC mit Kalibrierkurve
- Deep Sleep: 90 s wach (Refresh dauert 25–40 s bei Farb-ePaper),
  15 min Schlaf; KEY0 weckt das Gerät jederzeit manuell
- Fallback-/Fehleranzeige, wenn nach 20 s kein vollständiger HA-Datensatz
  eintrifft — sonst bleibt bei WLAN-/HA-Ausfall einfach das letzte Bild
  stehen (e-Paper hält sein Bild ohne Strom)
- Wartungsmodus per Taste: verhindert Deep Sleep, damit OTA-Updates
  zuverlässig funktionieren
- Debounce/Snapshot-Logik, damit das Display nur bei tatsächlich
  geänderten Werten neu gezeichnet wird (schont das e-Paper)

## Hardware

- Seeed Studio reTerminal E1002 (ESP32-S3, Farb-ePaper)
- Benötigte HA-Sensoren (Entity-IDs anpassen, falls abweichend):
  - `sensor.open_meteo_advanced_temperature_current`
  - `sensor.open_meteo_advanced_temperature_max_daily`
  - `sensor.open_meteo_advanced_temperature_min_daily`
  - `sensor.reterminal_niederschlagssumme_12h`
  - `sensor.reterminal_niederschlagswahrscheinlichkeit_max_12h`
  - (12h-Niederschlagsbalken-Attribut, siehe YAML-Kommentare)

## Setup

1. `secrets.yaml.example` nach `secrets.yaml` kopieren und ausfüllen
   (WLAN-Zugangsdaten, API-Verschlüsselungskey).
2. HA-Sensoren ggf. an deine eigenen Entity-IDs anpassen
   (Suche nach `platform: homeassistant` in der YAML).
3. Mit dem ESPHome Device Builder / `esphome run esphome-reterminal-e1002.yaml`
   flashen (min. ESPHome 2026.11.2 nötig).

```
.
├── esphome-reterminal-e1002.yaml   # Haupt-Konfiguration
├── secrets.yaml.example            # Vorlage für secrets.yaml
├── images/                         # Original-Wettericons
└── images_optimized/               # Komprimierte Icons (von der YAML genutzt)
```

## Hinweise

- `secrets.yaml` wird bewusst nicht mitgeliefert (siehe `.gitignore`).
- Die Konfiguration ist stark kommentiert (auf Deutsch) — Architektur-
  Entscheidungen (Snapshot/Staged-Werte, Debounce, Sleep-Timing) stehen
  direkt im YAML.
