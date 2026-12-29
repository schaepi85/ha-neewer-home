"""Bekannte Modelle der App "NEEWER Home".

Die Lampen melden sich als "NH-<Modellkennung>". Die Kennung steht fuer das
Modell, nicht fuer das einzelne Geraet.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .const import NAME_PREFIX
from .scenes import NF04_SCENES, Scene

# Name -> (Effektnummer, Richtung). Nummern sind nur fuer die NS03-Reihe
# belegt; an andere Modelle werden sie nicht gesendet.
NS03_EFFECTS: dict[str, tuple[int, int]] = {
    "TV Screen": (0xF2, 0),
    "TV Screen (two-way)": (0xF1, 0),
    "TV Screen (two-way, mirrored)": (0xF1, 1),
    "Ice Grains": (0xF8, 0),
    "Rice Snow": (0xF9, 0),
    "Northern Lights": (0xFA, 0),
    "Starstream": (0xFB, 0),
    "Superfluid": (0xFC, 0),
    "Meteor": (0xFD, 0),
    "Liquid Crystal": (0xFE, 0),
    "Southern Lights": (0xFF, 0),
    "Icelandic Blue": (0x31, 0),
    "Glacier Express": (0x32, 0),
    "Cloud Sea": (0x33, 0),
    "Snow Cabin": (0x34, 0),
    "Sea Fire": (0x35, 0),
    "Firefly Night": (0x36, 0),
    "Game": (0x37, 0),
    "Holiday": (0x38, 0),
    "Working": (0x39, 0),
    "Party": (0x3A, 0),
    "Fashion": (0x3B, 0),
    "Sport": (0x3C, 0),
    "Christmas": (0x3D, 0),
    "Valentine's Day": (0x3E, 0),
    "Halloween": (0x3F, 0),
    "Thanksgiving": (0x40, 0),
    "Mother's Day": (0x41, 0),
    "Father's Day": (0x42, 0),
    "Summer Song": (0x43, 0),
    "Sea Dream": (0x44, 0),
    "Love & Dream": (0x45, 0),
    "Spring Fishing": (0x46, 0),
    "Neon World": (0x47, 0),
    "Dream Mirror": (0x48, 0),
}


@dataclass(frozen=True)
class Model:
    """Was ueber ein Modell bekannt ist."""

    name: str
    known: bool = True
    effects: dict[str, tuple[int, int]] = field(default_factory=dict)
    # Szenen (Befehl 0x12), Name -> (Nummer, Inhalt).
    scenes: dict[str, tuple[int, Scene]] = field(default_factory=dict)
    # Farbtemperaturbereich in Kelvin; None = kein (belegter) Weisskanal.
    kelvin: tuple[int, int] | None = None
    # Waermer als der Weisskanal: (Kelvin, Farbton, Saettigung) der waermsten
    # Stufe. Bis dahin mischt die Integration das Licht mit den Farb-LEDs.
    warm: tuple[int, int, int] | None = None

    def warm_color(self, kelvin: float) -> tuple[float, float] | None:
        """Farbe fuer Weiss unterhalb des Weisskanals, sonst None."""
        if not self.kelvin or not self.warm or kelvin >= self.kelvin[0]:
            return None
        warmest, hue, saturation = self.warm
        # Zum Weisskanal hin nimmt die Saettigung um 30 % ab, etwa wie bei der
        # Umrechnung von Farbtemperatur in Farbe zwischen 2000 und 2700 K.
        share = (max(kelvin, warmest) - warmest) / (self.kelvin[0] - warmest)
        return float(hue), float(round(saturation * (1 - 0.3 * share)))


MODELS: dict[str, Model] = {
    "PD20250145": Model("NS03 TV-Hintergrundbeleuchtung (5 m)", effects=NS03_EFFECTS),
    "PD20250103": Model("NS03 TV-Hintergrundbeleuchtung (3 m)", effects=NS03_EFFECTS),
    "PD20250004": Model("NR01 Lichterkette"),
    "PD20250051": Model(
        "NF04 Stehlampe",
        scenes={
            name: (number, content)
            for number, (name, content) in enumerate(NF04_SCENES.items(), 1)
        },
        kelvin=(2700, 6500),
        warm=(2000, 30, 60),  # nach Augenmass neben Hue-Lampen mit 2000 K
    ),
}


def product_id(bluetooth_name: str) -> str:
    """Modellkennung aus dem Bluetooth-Namen."""
    return bluetooth_name.removeprefix(NAME_PREFIX).strip("\x00 ")


def get_model(bluetooth_name: str) -> Model:
    """Modell nachschlagen; Unbekanntes bekommt nur die Grundfunktionen."""
    pid = product_id(bluetooth_name)
    return MODELS.get(pid) or Model(pid, known=False)
