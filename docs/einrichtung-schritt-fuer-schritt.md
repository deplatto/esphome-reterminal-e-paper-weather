# reTerminal E1002 mit esphome-reterminal-e-paper-weather einrichten

Anleitung für das Projekt [esphome-reterminal-e-paper-weather](https://github.com/deplatto/esphome-reterminal-e-paper-weather) auf einem Seeed reTerminal E1002, mit Home Assistant als separatem Server im lokalen Netz. Geflasht wird über die ESPHome-Device-Builder-Erweiterung in Home Assistant, das Terminal hängt dafür per USB am HA-Server.

## Teil A: Wetterdaten in Home Assistant

### Open-Meteo Advanced installieren

Die Wetterdaten kommen über die Community-Integration "Open-Meteo Advanced", nicht über die eingebaute Open-Meteo-Integration. Im Marketplace danach suchen:

![Marketplace-Suche nach Open-Meteo Advanced](installation-screenshots/01-marketplace-suche.jpg)

Installation bestätigen:

![Installationsbestätigung](installation-screenshots/02-installations-bestaetigung.jpg)

Direkt danach öffnet sich der Einrichtungsassistent. Beim ersten Feld, dem Standortnamen, unbedingt "Open-Meteo Advanced" eintragen statt der Vorgabe "Open-Meteo" – daraus leitet Home Assistant die Entity-IDs ab (`weather.open_meteo_advanced_weather` usw.), und genau die erwartet die YAML später:

![Standort- und Modellwahl](installation-screenshots/03-standort-und-modell.jpg)

Bei den folgenden Schritten werden die Variablen ausgewählt, die als Sensoren erzeugt werden sollen. Für dieses Projekt reichen: Temperatur (aktuell), Niederschlag und Niederschlagswahrscheinlichkeit (stündlich), Temperatur max/min (täglich).

![Variablenauswahl, aktuelle Bedingungen](installation-screenshots/04-aktuelle-variablen.jpg)

Am Ende noch benennen und optional einem Bereich zuordnen:

![Benennen und zuordnen](installation-screenshots/05-benennen-und-zuordnen.jpg)

Direkt danach liefert die neue Weather-Entity schon Daten:

![Fertige Wetter-Entität mit Vorhersage](installation-screenshots/06-wetter-entitaet-fertig.jpg)

### Package-Datei anlegen

Die vier Sensoren, die das reTerminal am Ende anzeigt, kommen nicht direkt von Open-Meteo, sondern aus einem kleinen Template-Package (`homeassistant/reterminal_weather.yaml` im Repository), das die stündliche Vorhersage per `weather.get_forecasts` abruft und daraus Balkenwerte, Niederschlagssumme und eine Regenschirm-Empfehlung berechnet.

Dafür wird das Filebrowser-Add-on gebraucht. Wichtig: `/homeassistant/` im Container ist der echte Config-Ordner, nicht `/config/` (das ist Filebrowsers eigenes internes Verzeichnis).

![Filebrowser, Wurzelverzeichnis](installation-screenshots/07-filebrowser-wurzel.jpg)

Unter `/homeassistant/packages/` eine neue Datei `reterminal_weather.yaml` anlegen und den Inhalt aus `homeassistant/reterminal_weather.yaml` im Repository einfügen. Schneller geht es mit dem Upload-Button des Filebrowsers: damit lässt sich die Datei direkt aus dem lokal heruntergeladenen Repository hochladen, ohne den Inhalt per Hand reinzukopieren.

![Package-Datei mit Inhalt](installation-screenshots/08-package-datei-inhalt.jpg)

In der `configuration.yaml` dann einbinden:

```yaml
homeassistant:
  packages:
    reterminal_weather: !include packages/reterminal_weather.yaml
```

Vor dem Neustart die Konfiguration prüfen (Einstellungen → Werkzeuge → YAML-Tab → Konfiguration prüfen):

![Konfiguration erfolgreich geprüft](installation-screenshots/09-konfiguration-geprueft.jpg)

Danach einen vollständigen Neustart ausführen (nicht nur Neu laden, da neue Packages sonst nicht sauber greifen). Nach dem Neustart tauchen die vier reTerminal-Sensoren mit echten Werten auf:

![Sensoren nach dem Neustart](installation-screenshots/10-sensoren-nach-neustart.jpg)

Wer die vier `reterminal_*`-Sensoren schon selbst über eigene Templates führt, bindet dieses Package nicht zusätzlich ein. Doppelte `unique_id`s erzeugen sonst Entitäten mit `_2`-Suffix, und die YAML liest dann die falschen, leeren Sensoren.

## Teil B: Firmware bauen und aufs Gerät bringen

Die Haupt-YAML erwartet mindestens ESPHome 2026.11.2. Vor dem Flash im `substitutions:`-Block der YAML Ort (`location_name`) und die acht `entity_*`-Einträge auf die eigenen Entity-IDs prüfen, falls sie von denen oben abweichen – alles andere in der Datei bleibt unverändert.

### Dateien auf den HA-Server bringen

Für den Build werden drei Dinge gebraucht: die 16 PNG-Icons aus `images_optimized/`, die Haupt-YAML `esphome-reterminal-e1002.yaml` und eine `secrets.yaml` (aus der mitgelieferten `secrets.yaml.example`) mit WLAN-Zugangsdaten und einem selbst generierten API-Verschlüsselungsschlüssel (32 Byte, Base64, zum Beispiel per PowerShell: `[Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Max 256 }))`).

Der Filebrowser-Upload-Dialog öffnet dafür einen nativen Dateiauswahl-Dialog des Betriebssystems, der sich per Browser-Automatisierung nicht bedienen lässt. Funktioniert hat stattdessen das Terminal-Add-on: dort lassen sich Dateien direkt aus Base64-Text schreiben, ganz ohne Dateidialog.

![Terminal-Add-on in der Seitenleiste](installation-screenshots/11-terminal-addon.jpg)

Je Datei reicht ein einzeiliger Befehl:

```bash
echo '<base64-inhalt>' | base64 -d > /config/esphome/images_optimized/sunny.png
```

![Icon erfolgreich geschrieben](installation-screenshots/12-icon-geschrieben.jpg)

Nach allen 16 Dateien lohnt sich ein Abgleich der Dateigrößen (oder noch besser: MD5-Prüfsummen), weil beim Schreiben über die Zwischenablage gelegentlich eine Datei beschädigt ankommt:

![Alle 16 Icons vorhanden](installation-screenshots/13-alle-icons-vorhanden.jpg)

Die Haupt-YAML lässt sich alternativ auch direkt über den (versteckten) Datei-Input der Filebrowser-Seite hochladen, wenn man die Ingress-URL ohne den umschließenden Home-Assistant-Rahmen aufruft – darüber findet die Browser-Automatisierung das Eingabefeld, ohne den nativen Dialog auszulösen.

### ESPHome Builder: Gerät importieren und flashen

Sobald die YAML auf dem Server liegt, erkennt der ESPHome Builder das Gerät automatisch:

![Gerät im Device Builder](installation-screenshots/14-geraet-in-builder.jpg)

Beim Klick auf "Installieren" fragt ESPHome, wie das Gerät angeschlossen ist. Da das reTerminal per USB am HA-Server selbst hängt (nicht am PC, auf dem der Browser läuft), ist die richtige Wahl "An den Home Assistant Server angeschlossen":

![Installationsart wählen](installation-screenshots/15-installationsart-waehlen.jpg)

Anschließend die passende serielle Schnittstelle auswählen. Sind mehrere USB-Geräte am Server angeschlossen (in diesem Fall zusätzlich ein Zigbee-Stick), hilft meist der Gerätename zur Unterscheidung:

![Serielle Schnittstelle auswählen](installation-screenshots/16-serielle-schnittstelle.jpg)

Der Build lädt zunächst das ESP-IDF-Framework herunter (einmalig, beim ersten Mal mehrere Minuten), kompiliert dann rund 1300 Objektdateien und schreibt das Ergebnis per esptool aufs Gerät. Bei diesem Build dauerte das gesamte rund sechseinhalb Minuten:

![Installation abgeschlossen](installation-screenshots/17-installation-abgeschlossen.jpg)

## Warum das Display zunächst leer blieb

Nach dem ersten Flash verband sich das Gerät zwar mit dem WLAN und ging planmäßig in den Deep Sleep, das e-Paper-Display aktualisierte sich aber nicht. Grund: Die YAML liest Temperatur, Wetterzustand und Niederschlagsdaten über `platform: homeassistant`-Sensoren. Deren Werte kommen erst an, wenn Home Assistant eine aktive native ESPHome-API-Verbindung zum Gerät hält – und die gab es noch nicht, in Home Assistant tauchte das Gerät bis dahin nur als Netzwerkclient auf (unter "Entdeckt" erschien zudem ein unabhängiges Improv-via-BLE-Gerät, das mit dem reTerminal nichts zu tun hat):

![Automatisch entdeckte Integrationen](installation-screenshots/18-integration-entdeckt.jpg)

Die ESPHome-Integration lässt sich über Einstellungen → Geräte & Dienste → Integration hinzufügen → ESPHome manuell einrichten, mit der IP-Adresse des Geräts aus dem ESPHome-Log. Das Gerät muss dafür gerade wach sein – bei einem Deep-Sleep-Zyklus von 15 Minuten im Zweifel über die Wake-Taste (KEY0) am Gerät kurz aufwecken. Sobald die Verbindung steht, erkennt Home Assistant Gerätename und Sensoren direkt:

![Gerät erkannt, Batteriestand sichtbar](installation-screenshots/19-geraet-erkannt-batterie.jpg)

![Geräteseite mit allen Sensoren](installation-screenshots/20-geraeteseite-mit-sensoren.jpg)

Mit stehender Verbindung bekamen die `homeassistant:`-Sensoren im selben Wachzyklus ihre Werte, der eingebaute Datenvalidierungs-Check ließ den Redraw zu, und das Log bestätigte den abgeschlossenen Refresh:

![Log: Panel-Refresh erfolgreich abgeschlossen](installation-screenshots/21-log-panel-refresh.jpg)

Die RTC-Uhr im Gerät (PCF8563, batteriegepuffert) hatte zu dem Zeitpunkt bereits die richtige Zeit, lag also nicht an der fehlenden Anzeige. Ursache war allein die fehlende Sensordaten-Verbindung.

## Ergebnis

Mit eingerichteter ESPHome-Integration läuft das Gerät im vorgesehenen Rhythmus: etwa 90 Sekunden wach für Datenabruf und Display-Update, danach 15 Minuten Deep Sleep tagsüber beziehungsweise 60 Minuten nachts. Das Dashboard zeigt seither Wetterlage, Temperaturverlauf und Niederschlagswahrscheinlichkeit aus Home Assistant korrekt an.

Drei Tasten am Gerät sind für den Betrieb relevant: KEY0 weckt aus dem Deep Sleep und erzwingt einen Redraw, KEY2 löst im laufenden Betrieb einen manuellen Redraw aus, und KEY1 schaltet einen Wartungsmodus um, der den Deep Sleep sperrt. Für ein künftiges OTA-Update lohnt es sich, vorher KEY1 zu drücken, damit das Gerät während der Übertragung nicht zwischendurch schlafen geht.
