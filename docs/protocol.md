# Protokoll der NEEWER-Home-Lampen (Bluetooth)

Die Lampen der App „NEEWER Home“ melden sich als `NH-<Modellkennung>`, z. B. `NH-PD20250145`. Die Kennung steht für das Modell, nicht für das einzelne Gerät. Sie sprechen ein anderes Protokoll als die Foto- und Videoleuchten von NEEWER (`NEEWER-…`, `NW-…`, Pakete mit `0x78`).

## Quellen

- [NeewerTV, PROTOCOL.md](https://github.com/Hyper-Dragon/NeewerTV/blob/main/docs/PROTOCOL.md) (MIT, Hyper-Dragon): aus Mitschnitten an zwei NS03-Lichtbändern abgeleitet. Grundlage dieser Integration.
- [Bericht zur NR01-Lichterkette](https://github.com/darinlarimore/neewer-ble-homeassistant/issues/14): gleiche Dienste, gleiche Paketform, gleiche Befehle für Ein/Aus und Farbe.

Der Code dieser Integration ist eigenständig geschrieben. An eigener Hardware ist noch nichts davon bestätigt.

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

Prüfsumme: Summe aller vorherigen Bytes, unterste 8 Bit. Zahlen sind Big-Endian. Die lange Form gilt für `09`, `0D`, `0F`, `11`, `15`.

| Kennung | Bedeutung | Daten |
| --- | --- | --- |
| `08` | Zustand abfragen | `00` |
| `09` | Zustandsbericht | Modus, dann Abschnitte `<Länge 2><Typ><Inhalt>` |
| `0A` | Ein/Aus | `01` ein, `02` aus |
| `0B` | Helligkeit | `00`, ganze Prozent, Zehntel |
| `0D` | Farbe | Helligkeit (2), `01 64`, Farbton (2), Sättigung, `00 01 00` |
| `0F` | Effekt | siehe `protocol.effect()`; nur NS03 |

## Bewusst nicht enthalten

- **Weiß mit Farbtemperatur (`0C`)**: Die Kodierung ist für Modelle mit Weißkanal nicht belegt.
- **Effekte auf anderen Modellen als NS03**: Die Nummern gehören zum Modell. Unbekannte Werte können die Lampe in einen Modus bringen, aus dem sie nicht mehr reagiert.
- **Firmware-Befehle (`17`, `21`)**: werden nie gesendet.
