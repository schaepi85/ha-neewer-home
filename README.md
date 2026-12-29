# NEEWER Home (lokal) für Home Assistant

Steuert Lampen der App **NEEWER Home** direkt per Bluetooth aus Home Assistant: ohne Cloud, ohne Konto und ohne App.

> **Status: v0.4, getestet mit genau einem Modell, der Stehlampe NF04.** Die Befehle stammen aus einer veröffentlichten Protokollbeschreibung (siehe [docs/protocol.md](docs/protocol.md)); an der NF04 sind Ein/Aus, Helligkeit, Farbe und Weiß durch Rücklesen aus der Lampe bestätigt, die Szenen durch Hinsehen.

## Kompatibilität

Unterstützt werden Lampen, deren Bluetooth-Name mit `NH-` beginnt. Für Foto- und Videoleuchten (`NEEWER-…`, `NW-…`) ist diese Integration nicht gedacht.

| Lampe | Bluetooth-Name | Funktionen | Stand |
| --- | --- | --- | --- |
| NS03 TV-Hintergrundbeleuchtung, 5 m | `NH-PD20250145` | Ein/Aus, Helligkeit, Farbe, 35 Effekte | ❔ Protokoll beschrieben, hier ungetestet |
| NS03 TV-Hintergrundbeleuchtung, 3 m | `NH-PD20250103` | wie 5 m | ❔ Protokoll beschrieben, hier ungetestet |
| NR01 Lichterkette | `NH-PD20250004` | Ein/Aus, Helligkeit, Farbe | ❔ Protokoll teilweise beschrieben |
| NF04 Stehlampe | `NH-PD20250051` | Ein/Aus, Helligkeit, Farbe, Weiß 2000–6500 K (unter 2350 K mit den Farb-LEDs gemischt), 73 Szenen | ✅ getestet |
| andere | `NH-…` | Ein/Aus, Helligkeit, Farbe | ❔ unbekannt |

Farbtemperatur und Effekte weiterer Modelle folgen erst, wenn sie an echter Hardware belegt sind. Die Szenen der NF04 stehen in Home Assistant als Effekte der Lampe bereit. Sie tragen die Namen aus der App, die Farben und Bewegungen sind aber selbst gestaltet und sehen anders aus als dort.

## Voraussetzungen

- Home Assistant 2025.3 oder neuer.
- Ein Bluetooth-Empfänger in Reichweite der Lampe, der **aktive Verbindungen** aufbaut: ein Adapter am Home-Assistant-Gerät oder ein [ESPHome Bluetooth Proxy](https://esphome.io/projects/?type=bluetooth). Shelly-Geräte hören nur mit und reichen nicht.
- Die NEEWER-Home-App ist geschlossen. Die Lampe erlaubt nur eine Bluetooth-Verbindung, und die Integration hält sie dauerhaft offen. Wer die App zwischendurch braucht, deaktiviert die Integration so lange.

## Installation

Über den **Marketplace** in Home Assistant: *Über Link hinzufügen*, `https://github.com/schaepi85/ha-neewer-home` eintragen, installieren, Home Assistant neu starten. Von Hand: den Ordner `custom_components/neewer_home` nach `config/custom_components/` kopieren und neu starten.

Danach erscheint die Lampe unter *Einstellungen → Geräte & Dienste* als gefunden. Falls nicht: *Integration hinzufügen → NEEWER Home (lokal)*.

## Fehlersuche

- **„Home Assistant hört die Lampe, hat aber keinen Bluetooth-Empfänger …“**: Es sehen sie nur mithörende Geräte. Ein ESPHome Bluetooth Proxy in der Nähe der Lampe löst das.
- **Lampe wird nicht gefunden**: App schließen, denn eine verbundene Lampe ist für andere unsichtbar.
- **Testbericht**: *Geräte & Dienste → NEEWER Home → ⋮ → Diagnose herunterladen*. Die Datei enthält Modell und Rohpakete, aber keine Bluetooth-Adresse.

## Entwicklung

```
pip install pytest-homeassistant-custom-component
python -m pytest -q
```

Dazu die Bluetooth-Pakete in den Versionen aus `homeassistant/package_constraints.txt` (`habluetooth`, `bleak`, `serialx` …).

## Hinweis

Inoffizielles Projekt, keine Verbindung zu NEEWER. Der Code ist eigenständig geschrieben und enthält nichts vom Hersteller. Der Name NEEWER dient nur der Beschreibung der Kompatibilität. Auf Wunsch des Herstellers wird das Projekt entfernt.
