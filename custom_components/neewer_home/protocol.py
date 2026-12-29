"""Paketformat der NEEWER-Home-Lampen (ohne Home-Assistant-Abhaengigkeit).

Kurz: 7A <Kennung> <Laenge> <Daten> <Pruefsumme>
Lang: 7A <Kennung> <Laenge, 2 Byte big-endian> <Daten> <Pruefsumme>

Herkunft und Einzelheiten: docs/protocol.md
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .scenes import Scene

HEADER = 0x7A
CMD_QUERY = 0x08
CMD_STATE = 0x09
CMD_POWER = 0x0A
CMD_BRIGHTNESS = 0x0B
CMD_TEMPERATURE = 0x0C
CMD_COLOR = 0x0D
CMD_EFFECT = 0x0F
CMD_SCENE = 0x12

LONG_FORM = frozenset({0x09, 0x0D, 0x0F, 0x11, 0x12, 0x15})
MAX_FRAME = 1024

MODE_OFF = 0  # so meldet sich die ausgeschaltete NF04
MODE_WHITE = 1
MODE_COLOR = 2
MODE_SCENE = 3
SEGMENT_SWITCH = 0


def build(cmd: int, data: bytes) -> bytes:
    """Paket mit Laenge und Pruefsumme bauen."""
    length = len(data).to_bytes(2 if cmd in LONG_FORM else 1, "big")
    body = bytes([HEADER, cmd]) + length + data
    return body + bytes([sum(body) & 0xFF])


def _brightness(percent: float) -> bytes:
    """Prozent als (ganze Prozent, Zehntel)."""
    return bytes(divmod(round(min(max(percent, 0), 100) * 10), 10))


def query(current_only: bool = False) -> bytes:
    return build(CMD_QUERY, b"\x01" if current_only else b"\x00")


def power(on: bool) -> bytes:
    return build(CMD_POWER, b"\x01" if on else b"\x02")


def brightness(percent: float) -> bytes:
    return build(CMD_BRIGHTNESS, b"\x00" + _brightness(percent))


def temperature(kelvin: float, percent: float) -> bytes:
    """Weiss mit Farbtemperatur (Kelvin / 100)."""
    return build(
        CMD_TEMPERATURE, _brightness(percent) + bytes([round(kelvin / 100), 0, 1, 0])
    )


def color(hue: float, saturation: float, percent: float) -> bytes:
    """Eine Farbe fuer die ganze Lampe."""
    return build(
        CMD_COLOR,
        _brightness(percent)
        + b"\x01\x64"
        + (round(hue) % 360).to_bytes(2, "big")
        + bytes([round(min(max(saturation, 0), 100)), 0, 1, 0]),
    )


def effect(number: int, direction: int, percent: float, speed: int = 50) -> bytes:
    """Eingebauten Effekt starten."""
    # Zwei-Wege- und Vorgabeeffekte erwarten 0x32, Szenen 0x01 als "expand".
    expand = 0x32 if number >= 0xF0 else 0x01
    return build(
        CMD_EFFECT,
        _brightness(percent)
        + bytes([1, 1, 0, 0, 0, number, speed, 0, direction, expand, 1])
        + b"\x64\x00\x00\x3f",
    )


def scene(number: int, percent: float, content: Scene) -> bytes:
    """Szene starten.

    Ohne Inhalt bleibt die NF04 dunkel, meldet sich aber als eingeschaltet.
    """
    data = bytearray(number.to_bytes(2, "big") + _brightness(percent))
    data += bytes([1, 0, 0, 0])  # ein Abschnitt; Bedeutung der Nullen unbekannt
    data += bytes([content.motion.method, content.motion.mode, content.speed])
    data += bytes(6)  # vermutlich das Hauptlicht anderer Modelle
    data.append(len(content.colors))
    for hue, saturation, lightness in content.colors:
        data += bytes([lightness, *hue.to_bytes(2, "big"), saturation])
    return build(CMD_SCENE, bytes(data))


@dataclass(frozen=True)
class State:
    """Aus einem Zustandsbericht gelesene Werte; None = nicht enthalten."""

    mode: int
    on: bool | None = None
    brightness: float | None = None
    hs: tuple[float, float] | None = None
    scene: int | None = None
    kelvin: int | None = None


def parse_state(data: bytes) -> State | None:
    """Datenteil eines 0x09-Berichts auswerten.

    Die Abschnitte werden anhand ihrer Laenge durchlaufen, unbekannte
    uebersprungen: Anzahl und Reihenfolge haengen von der Firmware ab.
    """
    if not data:
        return None
    mode = data[0]
    segments: dict[int, bytes] = {}
    pos = 1
    while pos + 3 <= len(data):
        length = int.from_bytes(data[pos : pos + 2], "big")
        if length < 1 or pos + 2 + length > len(data):
            break
        segments[data[pos + 2]] = data[pos + 3 : pos + 2 + length]
        pos += 2 + length

    on = percent = hs = scene = kelvin = None
    if switch := segments.get(SEGMENT_SWITCH):
        on = switch[0] == 1
    if mode == MODE_COLOR and (seg := segments.get(MODE_COLOR)) and len(seg) >= 2:
        percent = min(seg[0] + seg[1] / 10, 100)
        if len(seg) >= 7 and seg[2] == 1:
            hs = (
                float(int.from_bytes(seg[4:6], "big") % 360),
                float(min(seg[6], 100)),
            )
    elif mode == MODE_WHITE and (seg := segments.get(MODE_WHITE)) and len(seg) >= 3:
        percent = min(seg[0] + seg[1] / 10, 100)
        kelvin = seg[2] * 100
    elif mode == MODE_SCENE and (seg := segments.get(MODE_SCENE)) and len(seg) >= 2:
        scene = int.from_bytes(seg[:2], "big")
        if len(seg) >= 4:
            percent = min(seg[2] + seg[3] / 10, 100)
    return State(mode, on, percent, hs, scene, kelvin)


class FrameReader:
    """Setzt Pakete zusammen, die auf mehrere Notifications verteilt ankommen."""

    def __init__(self) -> None:
        self._buffer = bytearray()

    def reset(self) -> None:
        self._buffer.clear()

    def feed(self, chunk: bytes) -> list[tuple[int, bytes]]:
        """Bytes aufnehmen, vollstaendige Pakete als (Kennung, Daten) liefern."""
        self._buffer += chunk
        frames: list[tuple[int, bytes]] = []
        while True:
            start = self._buffer.find(HEADER)
            if start < 0:
                self._buffer.clear()
                return frames
            del self._buffer[:start]
            if len(self._buffer) < 4:
                return frames
            cmd = self._buffer[1]
            head = 4 if cmd in LONG_FORM else 3
            total = head + int.from_bytes(self._buffer[2:head], "big") + 1
            if total > MAX_FRAME:
                del self._buffer[0]
                continue
            if len(self._buffer) < total:
                return frames
            if sum(self._buffer[: total - 1]) & 0xFF != self._buffer[total - 1]:
                del self._buffer[0]
                continue
            frames.append((cmd, bytes(self._buffer[head : total - 1])))
            del self._buffer[:total]
