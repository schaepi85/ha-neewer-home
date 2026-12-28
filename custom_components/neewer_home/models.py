"""Bekannte Modelle der App "NEEWER Home".

Die Lampen melden sich als "NH-<Modellkennung>". Die Kennung steht fuer das
Modell, nicht fuer das einzelne Geraet.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .const import NAME_PREFIX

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

# Szenen der NF04 in der Reihenfolge der App; die Nummer ist die Position ab 1.
# Anzeigenamen: translations/.
NF04_SCENES: tuple[str, ...] = (
    "rainbow",
    "starry_sky",
    "flame",
    "sunrise",
    "sunset",
    "cherry_blossom",
    "forest",
    "sea_of_flowers",
    "glacier",
    "waves",
    "deep_sea",
    "fireflies",
    "liquid_wave",
    "wheat_waves",
    "lotus_glade",
    "aurora",
    "gobi",
    "spring",
    "summer",
    "autumn",
    "winter",
    "meteor",
    "lightning",
    "rainstorm",
    "colorful",
    "movie",
    "tea_time",
    "dream",
    "morning",
    "afternoon",
    "leisure",
    "technology",
    "lazy",
    "summer_cool",
    "romantic",
    "meditation",
    "party",
    "birthday",
    "prom",
    "christmas",
    "halloween",
    "new_year",
    "fireworks",
    "sweet",
    "enthusiasm",
    "comfortable",
    "mysterious",
    "joy",
    "melancholic",
    "excited",
    "heartbeat",
    "dallas_football",
    "new_england_football",
    "kansas_city_football",
    "madrid_soccer",
    "barcelona_soccer",
    "manchester_soccer",
    "paris_soccer",
    "munich_soccer",
    "los_angeles_basketball",
    "golden_state_basketball",
    "chicago_basketball",
    "boston_basketball",
    "new_york_baseball",
    "los_angeles_baseball",
    "boston_baseball",
    "chicago_baseball",
    "san_francisco_baseball",
    "toronto_hockey",
    "montreal_hockey",
    "chicago_hockey",
    "new_york",
    "las_vegas",
)


@dataclass(frozen=True)
class Model:
    """Was ueber ein Modell bekannt ist."""

    name: str
    known: bool = True
    effects: dict[str, tuple[int, int]] = field(default_factory=dict)
    # Szenen (Befehl 0x12), Name -> Nummer.
    scenes: dict[str, int] = field(default_factory=dict)
    # Farbtemperaturbereich in Kelvin; None = kein (belegter) Weisskanal.
    kelvin: tuple[int, int] | None = None


MODELS: dict[str, Model] = {
    "PD20250145": Model("NS03 TV-Hintergrundbeleuchtung (5 m)", effects=NS03_EFFECTS),
    "PD20250103": Model("NS03 TV-Hintergrundbeleuchtung (3 m)", effects=NS03_EFFECTS),
    "PD20250004": Model("NR01 Lichterkette"),
    "PD20250051": Model(
        "NF04 Stehlampe",
        scenes={name: number for number, name in enumerate(NF04_SCENES, 1)},
        kelvin=(2700, 6500),
    ),
}


def product_id(bluetooth_name: str) -> str:
    """Modellkennung aus dem Bluetooth-Namen."""
    return bluetooth_name.removeprefix(NAME_PREFIX).strip("\x00 ")


def get_model(bluetooth_name: str) -> Model:
    """Modell nachschlagen; Unbekanntes bekommt nur die Grundfunktionen."""
    pid = product_id(bluetooth_name)
    return MODELS.get(pid) or Model(pid, known=False)
