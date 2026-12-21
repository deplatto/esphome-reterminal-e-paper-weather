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

## Ablauf in Kürze

1. Home Assistant vorbereiten: Open-Meteo-Integration einrichten, Package
   einbinden (Abschnitt "Home Assistant einrichten").
2. ESPHome installieren, `secrets.yaml` anlegen, das Gerät erstmals per
   USB flashen (Abschnitt "Setup").
3. Gerät in Home Assistant hinzufügen und die Sensoren prüfen.
4. Spätere Updates laufen per WLAN (Abschnitt "Updates einspielen").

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

### Open-Meteo-Integration

- **Ort:** Der Ort der Wetterdaten ergibt sich ausschließlich aus den
  Koordinaten (Latitude/Longitude), die du beim Einrichten der
  Open-Meteo-Integration eingibst (Vorbelegung: HA-Heimatstandort).
  `location_name` in der ESPHome-YAML ist nur die Beschriftung oben rechts
  auf dem Display und ändert nichts an den Daten.
- **Entity-IDs:** Sie setzen sich aus dem Namen zusammen, den du im ersten
  Schritt des Einrichtungsdialogs ("Location name") vergibst, plus dem
  Sensornamen. Die Vorbelegung dort ist laut Quellcode `Open-Meteo`, das
  ergäbe `sensor.open_meteo_temperature_current`. Die IDs in diesem Repo
  setzen den Namen `Open-Meteo Advanced` voraus. Vergib diesen Namen oder
  passe die IDs an (siehe unten).
- **Benötigte Variablen:** Die Sensoren entstehen nur für angekreuzte
  Variablen. Kreuze in Schritt 3 (Current) `temperature_2m` an und in
  Schritt 5 (Daily) `temperature_2m_max` und `temperature_2m_min`. Die
  `weather`-Entity muss aktiviert sein ("Create weather entity"). Die
  stündlichen Werte (Niederschlag, Wahrscheinlichkeit) holt die
  Weather-Entity laut Quellcode selbst, dafür sind keine Hourly-Sensoren
  nötig.
- **Sprache/Version:** Die Sensornamen sind im Quellcode der Integration
  fest auf Englisch hinterlegt (`Temperature (Current)`,
  `Temperature Max (Daily)`, `Temperature Min (Daily)`, `Weather`), nicht
  über Übersetzungen. Die HA-Sprache sollte die Entity-IDs daher nicht
  ändern. Das ist aus dem Code gelesen, nicht auf einer Instanz in anderer
  Sprache getestet. Eingesehen wurde Version 1.5.1. **Offen:** Mit welcher
  Version dieses Dashboard ursprünglich getestet wurde, ist nicht
  dokumentiert. Spätere Versionen können die Namen ändern.
- **Entity-IDs prüfen:** Öffne in Home Assistant Entwicklerwerkzeuge →
  Zustände und filtere nach `open_meteo`. Die vier Entitäten aus der
  Tabelle müssen mit exakt diesen IDs existieren. Weichen sie ab, trage die
  echten IDs im `substitutions:`-Block der ESPHome-YAML ein
  (`entity_weather`, `entity_temp_current`, `entity_temp_max`,
  `entity_temp_min`). Zusätzlich muss die Weather-ID im Package ersetzt
  werden: `homeassistant/reterminal_weather.yaml` ist nicht
  parametrierbar, `weather.open_meteo_advanced_weather` steht dort an 14
  Stellen. Per Suchen/Ersetzen durch die eigene ID tauschen.

### Package einbinden

1. `homeassistant/reterminal_weather.yaml` aus diesem Repo nach
   `/config/packages/reterminal_weather.yaml` kopieren (der Pfad im
   `!include` unten ist relativ zu `/config`).
2. In `configuration.yaml` eintragen:

```yaml
homeassistant:
  packages:
    reterminal_weather: !include packages/reterminal_weather.yaml
```

3. Home Assistant neu starten (Einstellungen → System → Neu starten). Ob
   „Template-Entitäten neu laden“ im Entwicklerwerkzeug allein genügt,
   wenn der `packages:`-Eintrag neu ist, ist hier nicht geprüft. Der Neustart
   ist der sichere Weg.
4. Die Sensoren aktualisieren sich alle 30 Minuten, beim HA-Start und beim
   Event `reterminal_force_weather_refresh`. Bis zum ersten Trigger sind
   alle `reterminal_*`-Sensoren `unavailable`. Das Display zeigt in dieser
   Zeit die Fehleranzeige ("Keine aktuellen Wetterdaten"), sofern es noch
   nie ein gültiges Bild hatte. Nach dem HA-Start läuft der Trigger von
   selbst. Zum sofortigen Auslösen: Entwicklerwerkzeuge → Ereignisse →
   Ereignistyp `reterminal_force_weather_refresh` → Ereignis auslösen.
5. Prüfen: Entwicklerwerkzeuge → Zustände, Filter `reterminal_`. Es müssen
   4 Sensoren mit Werten statt `unavailable` erscheinen. Der Balken-Sensor
   muss 12 Zahlen enthalten, `regenschirm_noetig` den Wert `ja` oder `nein`.

> **Wichtig:** Wer die `reterminal_*`-Sensoren bereits selbst definiert
> hat (z. B. über ein eigenes Template), bindet dieses Package **nicht
> zusätzlich** ein. Doppelte `unique_id`s führen zu Entitäten mit
> `_2`-Suffix, und die ESPHome-YAML liest dann die falschen (leeren)
> Sensoren.

## Setup

### 1. ESPHome installieren

Du brauchst ESPHome in mindestens Version 2026.11.2. Es gibt zusätzlich
ein bestätigtes kritisches Sicherheitsupdate auf 2026.11.3 (behebt eine
Schwachstelle in der `orjson`-Bibliothek des ESPHome Device Builders;
bereits geflashte Geräte selbst sind laut Advisory nicht betroffen, nur
der Builder/die Entwicklungsumgebung) — siehe
[ESPHome-Blog](https://esphome.io/blog/2026/12/11/critical-security-update-in-esphome-2026-11-3/).
Nimm daher mindestens 2026.11.3.

- **Home Assistant (Add-on bzw. App „ESPHome Device Builder“):**
  installieren über den Add-on-Store von Home Assistant. Updates erscheinen
  dort wie bei anderen Add-ons als Update-Hinweis (laut ESPHome-FAQ).
  Ist das Add-on älter als 2026.11.2, zuerst aktualisieren, sonst bricht
  der Build wegen `min_version` ab.
- **Kommandozeile:** `pip install esphome` bzw. zum Aktualisieren
  `pip3 install -U esphome`.

### 2. Dateien bereitstellen und secrets anlegen

1. Repo herunterladen oder klonen. Die Datei
   `esphome-reterminal-e1002.yaml` und der Ordner `images_optimized/`
   müssen im ESPHome-Konfigurationsordner nebeneinander liegen (beim Add-on
   der Ordner `esphome` in der HA-Konfiguration). Die Bildpfade in der
   YAML sind relativ dazu.
2. `secrets.yaml.example` nach `secrets.yaml` kopieren (im selben
   Ordner wie die YAML) und ausfüllen.
   - `api_encryption_key` erzeugen: `openssl rand -base64 32`. Merke dir
     den Wert, du brauchst ihn beim Hinzufügen in Home Assistant.
   - Das Gerät funktioniert nur in einem 2,4-GHz-WLAN (laut Seeed-Wiki ist nur
     2,4 GHz verbaut).
3. Optional: Ort und Entity-IDs im `substitutions:`-Block oben in der YAML
   anpassen (siehe „Open-Meteo-Integration“ oben).

### 3. Erster Flash per USB

Die erste Installation muss per Kabel erfolgen. Danach geht es per WLAN.

1. Das Gerät mit einem USB-C-Datenkabel an den Rechner anschließen, auf dem
   der Browser (bzw. `esphome`) läuft. Der Netzschalter auf der Rückseite
   muss auf ON stehen ([Seeed-Wiki](https://wiki.seeedstudio.com/getting_started_with_reterminal_e1002/)).
   Ein reines Ladekabel ohne Datenleitungen genügt nicht.
2. Das Board hat eine CH340K-USB-UART-Brücke. Es muss als serieller Port
   erkannt werden (unter Windows als COM-Port). Unter macOS ist der
   WCH-CH34x-Treiber nötig (`CH34xVCPDriver.pkg`), danach ggf. unter
   Systemeinstellungen → Allgemein → Anmeldeobjekte & Erweiterungen →
   Treiber-Erweiterungen aktivieren ([Seeed-Wiki](https://wiki.seeedstudio.com/getting_started_with_reterminal_e1002/)).
3. Das Gerät muss wach sein. Laut Seeed-Wiki lässt sich ein schlafendes Gerät
   nicht flashen: Wird kein Flash-Fortschritt angezeigt, die grüne Taste
   oben (KEY0) drücken und erneut versuchen. Ob zusätzlich ein spezieller
   Boot-Modus nötig ist, steht weder in der ESPHome-Doku noch im
   Seeed-Wiki. **Offen:** Hier nicht verifiziert, nur bei Problemen
   weiter nachforschen.
4. Flashen:
   - **Device Builder (Add-on):** Device anlegen (z. B. „Import from File“ mit
     der YAML), dann „Install“ → „Plug into this computer“
     und den Port wählen. Das nutzt WebSerial, das nur in einem sicheren
     Kontext (HTTPS oder `localhost`) funktioniert — ein Browser-Limit, keine
     ESPHome-Einstellung. Ist HA nur per `http://` erreichbar, bietet der
     Device Builder WebSerial gar nicht erst an und verweist automatisch auf
     [ESPHome Web](https://web.esphome.io) (das immer über HTTPS läuft); dort
     „Manual download“ wählen und die heruntergeladene Datei direkt mit
     ESPHome Web flashen.
   - **Kommandozeile:** `esphome run esphome-reterminal-e1002.yaml`, dann
     den USB-Port wählen.
   - Der erste Build dauert mehrere Minuten, weil Toolchain und Schriften
     geladen werden.

#### Alternative: fertige Firmware aus der CI

Der CI-Workflow (`.github/workflows/esphome.yml`) baut bei Änderungen die
Firmware und lädt `firmware.factory.bin` 14 Tage lang als Artefakt hoch
(GitHub → Actions → Lauf → Artifacts, Anmeldung bei GitHub nötig). Das
Artefakt ist ein ZIP. Mit dem dort enthaltenen `firmware.factory.bin` kann
man ohne lokalen Build per [ESPHome Web](https://web.esphome.io)
flashen: Gerät verbinden, „Connect“, Port wählen, „Install“ und die Datei
auswählen. Die Datei wird laut ESPHome-FAQ lokal im Browser verarbeitet.

Einschränkungen:

- Die CI baut mit den Dummy-Werten aus dem Workflow (`ci-dummy-ssid`, ein
  festes Dummy-API-Key). Eine so geflashte Firmware verbindet sich nicht
  mit deinem WLAN und lässt sich nicht mit deinem Key in HA einbinden. Als
  Quelle für ein produktives Gerät taugt das Artefakt nicht. Es dient nur
  zum Prüfen, ob Hardware und Flash-Weg funktionieren.
- **Offen:** Ob ESPHome Web diese konkrete, von der CI gebaute
  `firmware.factory.bin` ohne Besonderheiten annimmt, ist nicht auf einem
  Gerät getestet. Das "Factory"-Format (enthält Bootloader und
  Partitionstabelle, im Unterschied zu `firmware.ota.bin`) ist laut
  mehreren Community-Anleitungen (u. a. Home Assistant Community Forum)
  der richtige Weg für ein noch leeres/unbespieltes Gerät über
  "Manual download" in ESPHome Web — eine eindeutige Aussage dazu in der
  offiziellen ESPHome-Doku wurde hier nicht gefunden. Ein Weg für eigene
  Zugangsdaten ohne lokalen Build existiert nicht, da WLAN-Daten und Key
  beim Kompilieren eingebacken werden.

### 4. Gerät in Home Assistant hinzufügen

1. Nach dem Flash startet das Gerät, verbindet sich mit dem WLAN und holt
   Daten. Beachte, dass es im Deep Sleep nur 90 s pro Zyklus wach ist
   (Ruhephase 15 min bzw. 60 min nachts). Ist es eingeschlafen, mit KEY0 wecken.
2. Home Assistant erkennt das Gerät laut ESPHome-Doku automatisch (wenn
   mDNS im Netz funktioniert): Einstellungen → Geräte & Dienste →
   „reterminal-e1002“ → Konfigurieren. Fragt Home Assistant nach dem
   Verschlüsselungsschlüssel, den Wert `api_encryption_key` aus
   `secrets.yaml` eintragen.
3. Alternativ von Hand: Integration „ESPHome“ hinzufügen und als Host
   `reterminal-e1002.local` oder die IP-Adresse eingeben (der Host-Name
   kommt aus `device_name`). Auch dann den API-Key eintragen.
   Da das Gerät meist schläft, schlägt das Hinzufügen fehl, wenn es gerade
   nicht wach ist: vorher KEY0 drücken.
4. Die Option „Allow the device to perform Home Assistant actions“ ist
   **nicht** nötig. Laut ESPHome-Doku (Komponente `api`) betrifft sie nur
   die Aktionen `homeassistant.action` und `homeassistant.event`, mit denen
   das Gerät Dienste in HA aufruft. Diese Konfiguration nutzt nur
   `platform: homeassistant`-Sensoren, die Zustände aus HA lesen.
5. Im Gerät erscheinen die Sensoren des Boards (Temperatur, Luftfeuchtigkeit,
   Tasten). Das Dashboard bezieht seine Wetterdaten über die API aus den
   8 Entitäten oben.
6. Prüfen: Nach dem nächsten Wachzyklus muss das Display das Dashboard
   zeigen (Refresh dauert 25–40 s). Zeigt es "Keine aktuellen Wetterdaten",
   siehe Fehlersuche.

## Updates einspielen

Im Normalbetrieb ist das Gerät im Deep Sleep und per WLAN nicht erreichbar.
OTA-Updates funktionieren nur im Wachzustand. Dafür gibt es den Wartungsmodus:

1. KEY0 (rechts, grün) drücken, falls das Gerät schläft. Es ist dann 90 s
   wach.
2. Innerhalb dieser Zeit KEY1 (Mitte) drücken. Das sperrt den Deep Sleep.
   Im Log erscheint "Wartungsmodus AKTIVIERT". Das Gerät bleibt wach.
3. Im Device Builder „Install“ → „Wirelessly“ bzw. `esphome run
   esphome-reterminal-e1002.yaml` und das Gerät als Ziel wählen.
4. Nach dem Update KEY1 erneut drücken (Wartungsmodus aus). Das Gerät geht
   dann wieder schlafen. Ein Update startet das Gerät ohnehin neu, danach
   gilt wieder der normale Zyklus (Wartungsmodus ist nicht persistent).
5. Im Wartungsmodus wird die Akkuspannung jede Minute gemessen und das Gerät
   verbraucht dauerhaft Strom. Den Modus nicht dauerhaft aktiv lassen.

## Fehlersuche

| Symptom | Mögliche Ursache | Was tun |
|---|---|---|
| Display leer oder "Keine aktuellen Wetterdaten" | Nach 20 s kam kein vollständiger HA-Datensatz an: `reterminal_*`-Sensoren `unavailable` (Package fehlt, HA nicht neu gestartet, Event noch nicht ausgelöst), falsche Entity-IDs, Gerät nicht in HA hinzugefügt, WLAN/API nicht erreichbar | Entwicklerwerkzeuge → Zustände: Filter `reterminal_` und `open_meteo`. Event `reterminal_force_weather_refresh` auslösen. IDs mit dem `substitutions:`-Block vergleichen. Gerät in HA hinzufügen (API-Key). Log: `esphome logs esphome-reterminal-e1002.yaml` bei aktivem Wartungsmodus |
| Rotes "Daten veraltet" unten links | Seit mehr als `stale_hours` (Default 3 h) kein erfolgreicher Refresh. Das Display zeigt das letzte bekannte Dashboard | WLAN, HA-Erreichbarkeit und Sensoren prüfen (siehe oben). Der Hinweis verschwindet beim nächsten erfolgreichen Redraw. "Stand: ..." unten rechts zeigt den letzten Erfolg |
| Sensoren `unavailable` | Vor dem ersten Trigger normal. Danach: Weather-Entity liefert keine Vorhersage (`weather.get_forecasts` schlägt fehl) oder falsche Weather-ID im Package | Event auslösen und abwarten. Weather-ID im Package prüfen (14 Stellen). Entwicklerwerkzeuge → Aktionen: `weather.get_forecasts` mit `type: hourly` testen |
| Sensoren mit `_2`-Suffix, ESPHome liest leere Werte | `reterminal_*`-Sensoren sind doppelt definiert (eigenes Template plus Package, gleiche `unique_id`) | Nur eine Definition behalten, doppelte Entitäten in HA entfernen |
| Temperaturwerte fehlen, `open_meteo`-Entitäten fehlen | Variablen bei der Integration nicht angekreuzt oder anderer Name vergeben | Integration → Konfigurieren: Current `temperature_2m` sowie Daily `temperature_2m_max`/`_min` aktivieren. Entity-IDs prüfen |
| OTA-Update schlägt fehl oder Gerät nicht erreichbar | Gerät im Deep Sleep; Wartungsmodus nicht aktiv; kein mDNS | KEY0, dann KEY1 (siehe "Updates einspielen"). Bei fehlendem mDNS die IP-Adresse statt `.local` verwenden, sonst per USB flashen |
| Flash per USB startet nicht | Kein Datenkabel, Netzschalter aus, Gerät schläft, Treiber fehlt | Kabel/Schalter prüfen, KEY0 drücken, unter macOS CH340-Treiber installieren. Boot-Modus: offen, siehe Setup |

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
