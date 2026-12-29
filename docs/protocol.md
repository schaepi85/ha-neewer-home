# Protokoll der NEEWER-Home-Lampen (Bluetooth)

Die Lampen der App „NEEWER Home“ melden sich als `NH-<Modellkennung>`, z. B. `NH-PD20250145`. Die Kennung steht für das Modell, nicht für das einzelne Gerät. Sie sprechen ein anderes Protokoll als die Foto- und Videoleuchten von NEEWER (`NEEWER-…`, `NW-…`, Pakete mit `0x78`).

## Quellen

- [NeewerTV, PROTOCOL.md](https://github.com/Hyper-Dragon/NeewerTV/blob/main/docs/PROTOCOL.md) (MIT, Hyper-Dragon): aus Mitschnitten an zwei NS03-Lichtbändern abgeleitet. Grundlage dieser Integration.
- [Bericht zur NR01-Lichterkette](https://github.com/darinlarimore/neewer-ble-homeassistant/issues/14): gleiche Dienste, gleiche Paketform, gleiche Befehle für Ein/Aus und Farbe.

Der Code dieser Integration ist eigenständig geschrieben. An einer NF04 (`PD20250051`) bestätigt: Verbindung, `08`, `09`, `0A`, `0B`, `0C`, `0D`, `12`.

## Verbindung

| Zweck | UUID |
| --- | --- |
| Dienst | `69400001-b5a3-f393-e0a9-e50e24dcca99` |
| Schreiben | `69400002-…` |
| Benachrichtigung | `69400003-…` |

Keine Kopplung, kein Schlüssel, genau eine Verbindung gleichzeitig. Eine verbundene Lampe sendet keine Funkkennung mehr und ist für andere unsichtbar.

## Pakete

```
kurz: 7A <Kennung> <Länge>          <Daten> <Prüfsumme>
lang: 7A <Kennung> <Länge, 2 Byte>  <Daten> <Prüfsumme>
```

Prüfsumme: Summe aller vorherigen Bytes, unterste 8 Bit. Zahlen sind Big-Endian. Die lange Form gilt für `09`, `0D`, `0F`, `11`, `12`, `15`.

| Kennung | Bedeutung | Daten |
| --- | --- | --- |
| `08` | Zustand abfragen | `00` |
| `09` | Zustandsbericht | Modus, dann Abschnitte `<Länge 2><Typ><Inhalt>` |
| `0A` | Ein/Aus | `01` ein, `02` aus |
| `0B` | Helligkeit | `00`, ganze Prozent, Zehntel |
| `0C` | Weiß (an der NF04 bestätigt) | Helligkeit (2), Kelvin/100, `00 01 00` |
| `0D` | Farbe | Helligkeit (2), `01 64`, Farbton (2), Sättigung, `00 01 00` |
| `0F` | Effekt | siehe `protocol.effect()`; nur NS03 |
| `12` | Szene (an der NF04 bestätigt) | Szenennummer (2), Helligkeit (2), Inhalt; siehe unten |

## Zustandsbericht der NF04

Die NF04 beantwortete `08 00` nur einmal je Verbindung, `08 01` danach ebenfalls nicht. Die Integration verbindet sich deshalb höchstens alle fünf Minuten neu, um Änderungen von außen zu bemerken. Abschnitt Typ `1` (Weiß) lautet `<Helligkeit 2><Kelvin/100>`.

Die Integration nutzt den Weißkanal der NF04 von 2700 bis 6500 K. Unter 2350 K mischt sie das Licht mit dem Farbbefehl (Farbton 30, Sättigung 75), dazwischen bleibt sie bei 2700 K. Die Mischung ist nach Augenmaß neben Philips-Hue-Lampen mit 2000 K abgestimmt. Blassere Mischungen (Sättigung 60) wirkten violett.

Ausgeschaltet meldet sie Modus `0`.

## Szenen der NF04

Die Nummern laufen ab 1 in der Reihenfolge, in der die App die Szenen zeigt (Natürlich, Leben, Festival, Emotional, Sport; 73 Stück, siehe `NF04_SCENES` in `scenes.py`). Durch Antippen in der App und Rücklesen belegt sind 1, 3, 25, 36 und 52, die übrigen ergeben sich aus der Reihenfolge.

Abschnitt Typ `3` lautet `<Szenennummer 2><Helligkeit 2>`. Die Lampe kennt nur die Nummer. Wie die Szene aussieht, muss jeder Befehl mitschicken. Ohne Inhalt bleibt sie dunkel, meldet aber „an“ und den Szenenmodus: **Rücklesen beweist hier kein Licht.** Der Aufbau ist durch Hinsehen an einer NF04 ermittelt:

| Byte | Bedeutung |
| --- | --- |
| 0–1 | Szenennummer |
| 2–3 | Helligkeit (ganze Prozent, Zehntel) |
| 4 | `01`, vermutlich die Zahl der Abschnitte. Bei `00` merkt sich die Lampe nur die Nummer |
| 5–7 | `00 00 00`, Bedeutung unbekannt |
| 8–9 | Bewegung, siehe unten |
| 10 | Tempo (30 ruhig, 100 rasend) |
| 11–16 | `00`, Bedeutung unbekannt |
| 17 | Anzahl der Farben (getestet bis 7) |
| ab 18 | je Farbe: Helligkeit, Farbton (2), Sättigung |

| Bytes 8–9 | Gesehen |
| --- | --- |
| `04 03` | Farben laufen von unten nach oben |
| `03 03` | Farben verlaufen und flackern, wandern dabei nach oben |
| `03 04` | Farben wechseln sich ab, teils über die ganze Lampe |
| `05 05` | die ganze Lampe wechselt die Farbe |
| `02 01`, `02 02` | zwei Farben im Wechsel |
| `04 04` | eine Farbe, fast konstant |
| `01 01`, `06 05` | dunkel |

Die Farben in `scenes.py` sind selbst gewählt und entsprechen nicht denen der App. `12` schaltet eine ausgeschaltete Lampe nicht ein. Auch Nummern, die es nicht gibt, nimmt sie an; die Integration sendet nur die aus der Liste.

## Bewusst nicht enthalten

- **Effekte auf anderen Modellen als NS03**: Die Nummern gehören zum Modell. Unbekannte Werte können die Lampe in einen Modus bringen, aus dem sie nicht mehr reagiert.
- **Firmware-Befehle (`17`, `21`)**: werden nie gesendet.
