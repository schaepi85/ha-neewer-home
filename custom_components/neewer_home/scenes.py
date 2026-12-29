"""Szenen der NF04.

Die Lampe kennt von einer Szene nur die Nummer. Farben, Bewegung und Tempo muss
jeder Aufruf mitschicken. Die Farben hier sind selbst gewaehlt, nicht die der App.
"""

from __future__ import annotations

from dataclasses import dataclass

# (Farbton 0-359, Saettigung 0-100, Helligkeit 0-100)
Color = tuple[int, int, int]


@dataclass(frozen=True)
class Motion:
    """Bewegung, so wie sie an der NF04 zu sehen ist."""

    method: int
    mode: int


FLOW = Motion(4, 3)  # Farben laufen von unten nach oben
TWINKLE = Motion(3, 3)  # Farben verlaufen und flackern, wandern dabei nach oben
SWAP = Motion(3, 4)  # Farben wechseln sich ab, je nach Tempo ganzflaechig
CYCLE = Motion(5, 5)  # die ganze Lampe wechselt die Farbe


@dataclass(frozen=True)
class Scene:
    """Inhalt einer Szene."""

    motion: Motion
    speed: int  # 30 ist ruhig, 100 rast
    colors: tuple[Color, ...]


def _scene(motion: Motion, speed: int, *colors: tuple[int, ...]) -> Scene:
    """Szene mit Farben als (Farbton, Saettigung[, Helligkeit])."""
    return Scene(motion, speed, tuple((*c, 100)[:3] for c in colors))


# Reihenfolge wie in der App: Die Nummer der Szene ist die Position ab 1.
# Anzeigenamen: translations/.
NF04_SCENES: dict[str, Scene] = {
    # Natur
    "rainbow": _scene(
        FLOW,
        40,
        (0, 100),
        (30, 100),
        (55, 100),
        (120, 100),
        (190, 100),
        (240, 100),
        (285, 100),
    ),
    "starry_sky": _scene(
        TWINKLE, 30, (230, 100, 40), (240, 100, 25), (220, 30), (250, 90, 40)
    ),
    "flame": _scene(
        TWINKLE, 60, (5, 100), (18, 100), (30, 100), (12, 100, 70), (42, 95)
    ),
    "sunrise": _scene(FLOW, 20, (350, 90, 60), (15, 100), (30, 95), (42, 80), (45, 40)),
    "sunset": _scene(
        FLOW, 20, (280, 80, 60), (330, 90, 80), (10, 100), (25, 100), (38, 95)
    ),
    "cherry_blossom": _scene(TWINKLE, 30, (340, 45), (345, 25), (330, 60), (350, 35)),
    "forest": _scene(SWAP, 25, (120, 100, 70), (100, 90), (140, 100, 60), (80, 85)),
    "sea_of_flowers": _scene(
        SWAP, 30, (320, 80), (50, 90), (280, 75), (350, 85), (110, 80, 70)
    ),
    "glacier": _scene(FLOW, 20, (195, 40), (205, 70), (190, 20), (215, 80, 80)),
    "waves": _scene(FLOW, 35, (210, 100), (195, 80), (225, 100, 70), (185, 60)),
    "deep_sea": _scene(
        FLOW, 20, (230, 100, 50), (215, 100, 70), (240, 100, 40), (195, 100, 60)
    ),
    "fireflies": _scene(
        TWINKLE, 35, (70, 100), (110, 100, 25), (60, 95), (130, 100, 20)
    ),
    "liquid_wave": _scene(FLOW, 35, (180, 90), (260, 80), (300, 80), (210, 95)),
    "wheat_waves": _scene(FLOW, 30, (42, 90), (36, 100), (48, 75), (30, 95, 80)),
    "lotus_glade": _scene(SWAP, 25, (325, 55), (140, 80, 70), (335, 35), (160, 70, 80)),
    "aurora": _scene(
        FLOW, 25, (150, 100), (130, 90), (175, 90), (270, 80), (290, 70, 80)
    ),
    "gobi": _scene(FLOW, 20, (28, 90), (35, 75), (18, 95, 80), (40, 60)),
    "spring": _scene(SWAP, 30, (95, 80), (340, 50), (55, 75), (130, 70)),
    "summer": _scene(SWAP, 35, (48, 95), (190, 90), (30, 100), (170, 85)),
    "autumn": _scene(SWAP, 25, (22, 100), (38, 100), (5, 95, 80), (48, 90)),
    "winter": _scene(TWINKLE, 25, (200, 30), (210, 60), (0, 0), (220, 50, 80)),
    "meteor": _scene(
        FLOW, 75, (220, 20), (225, 90, 50), (235, 100, 20), (240, 100, 10)
    ),
    "lightning": _scene(
        TWINKLE, 90, (220, 10), (235, 100, 15), (250, 90, 25), (225, 15)
    ),
    "rainstorm": _scene(
        FLOW, 65, (215, 80, 60), (205, 50), (225, 90, 40), (210, 30, 80)
    ),
    # Leben
    "colorful": _scene(
        SWAP, 45, (0, 100), (60, 100), (120, 100), (200, 100), (300, 100)
    ),
    "movie": _scene(SWAP, 20, (25, 95, 60), (260, 80, 50), (35, 90, 60), (230, 85, 50)),
    "tea_time": _scene(TWINKLE, 20, (35, 80), (28, 90), (45, 65), (90, 50, 70)),
    "dream": _scene(FLOW, 20, (270, 60), (310, 50), (220, 60), (330, 40)),
    "morning": _scene(FLOW, 20, (45, 45), (38, 65), (200, 25), (50, 30)),
    "afternoon": _scene(TWINKLE, 20, (40, 60), (45, 45), (35, 75), (50, 35)),
    "leisure": _scene(SWAP, 20, (170, 60), (45, 60), (150, 50), (30, 70)),
    "technology": _scene(FLOW, 55, (190, 100), (220, 100), (270, 100), (200, 60)),
    "lazy": _scene(TWINKLE, 15, (30, 85), (24, 90, 80), (36, 75), (18, 85, 70)),
    "summer_cool": _scene(FLOW, 30, (175, 75), (190, 60), (160, 65), (200, 80)),
    "romantic": _scene(TWINKLE, 25, (340, 90), (320, 80), (355, 95, 80), (330, 55)),
    "meditation": _scene(CYCLE, 15, (260, 60), (220, 60), (180, 50), (290, 50)),
    # Feste
    "party": _scene(SWAP, 80, (300, 100), (190, 100), (60, 100), (120, 100), (0, 100)),
    "birthday": _scene(SWAP, 55, (330, 90), (50, 95), (190, 90), (280, 85), (25, 100)),
    "prom": _scene(TWINKLE, 40, (45, 70), (280, 75), (330, 60), (40, 40)),
    "christmas": _scene(
        SWAP, 35, (0, 100), (125, 100), (42, 85), (0, 100, 70), (130, 100, 70)
    ),
    "halloween": _scene(
        TWINKLE, 50, (25, 100), (280, 100), (18, 100, 80), (110, 100, 70)
    ),
    "new_year": _scene(TWINKLE, 55, (45, 80), (0, 100), (50, 45), (25, 100)),
    "fireworks": _scene(
        TWINKLE, 85, (0, 100), (50, 90), (210, 100), (300, 95), (0, 0), (240, 100, 10)
    ),
    # Stimmung
    "sweet": _scene(TWINKLE, 25, (335, 50), (20, 45), (300, 35), (350, 60)),
    "enthusiasm": _scene(FLOW, 65, (0, 100), (20, 100), (45, 100), (340, 100)),
    "comfortable": _scene(TWINKLE, 15, (32, 75), (38, 60), (28, 85), (42, 50)),
    "mysterious": _scene(
        FLOW, 20, (275, 100, 70), (250, 100, 50), (300, 90, 60), (190, 100, 50)
    ),
    "joy": _scene(SWAP, 50, (50, 100), (30, 100), (330, 80), (90, 90)),
    "melancholic": _scene(
        FLOW, 15, (225, 80, 60), (240, 70, 50), (210, 60, 70), (260, 60, 50)
    ),
    "excited": _scene(SWAP, 80, (350, 100), (20, 100), (300, 100), (50, 100)),
    "heartbeat": _scene(
        CYCLE, 60, (0, 100), (350, 100, 15), (0, 100, 80), (350, 100, 10)
    ),
    # Sport
    "dallas_football": _scene(FLOW, 40, (220, 100), (210, 15), (225, 90, 70)),
    "new_england_football": _scene(FLOW, 40, (225, 100, 80), (355, 95), (0, 0)),
    "kansas_city_football": _scene(FLOW, 40, (355, 100), (45, 100), (355, 100, 80)),
    "madrid_soccer": _scene(FLOW, 40, (0, 0), (45, 80), (250, 70)),
    "barcelona_soccer": _scene(FLOW, 40, (225, 100), (345, 100, 80), (48, 100)),
    "manchester_soccer": _scene(FLOW, 40, (0, 100), (48, 100), (0, 100, 70)),
    "paris_soccer": _scene(FLOW, 40, (220, 100, 80), (355, 95), (0, 0)),
    "munich_soccer": _scene(FLOW, 40, (355, 100), (0, 0), (215, 100)),
    "los_angeles_basketball": _scene(FLOW, 40, (275, 90), (45, 100), (275, 90, 70)),
    "golden_state_basketball": _scene(FLOW, 40, (220, 100), (46, 100), (220, 100, 70)),
    "chicago_basketball": _scene(FLOW, 40, (350, 100), (0, 0, 60), (350, 100, 60)),
    "boston_basketball": _scene(FLOW, 40, (145, 100), (0, 0), (145, 100, 70)),
    "new_york_baseball": _scene(FLOW, 40, (220, 100, 70), (0, 0), (215, 60)),
    "los_angeles_baseball": _scene(FLOW, 40, (212, 100), (0, 0), (355, 95)),
    "boston_baseball": _scene(FLOW, 40, (352, 100), (222, 100, 60), (0, 0)),
    "chicago_baseball": _scene(FLOW, 40, (218, 100), (355, 100), (0, 0)),
    "san_francisco_baseball": _scene(FLOW, 40, (16, 100), (40, 50), (16, 100, 70)),
    "toronto_hockey": _scene(FLOW, 40, (218, 100), (0, 0), (218, 100, 70)),
    "montreal_hockey": _scene(FLOW, 40, (352, 100), (0, 0), (222, 100)),
    "chicago_hockey": _scene(FLOW, 40, (352, 100), (0, 0), (45, 95)),
    "new_york": _scene(TWINKLE, 45, (215, 80), (45, 85), (320, 85), (0, 0)),
    "las_vegas": _scene(
        SWAP, 70, (320, 100), (45, 100), (190, 100), (0, 100), (280, 100)
    ),
}
