from dataclasses import astuple, dataclass


@dataclass(frozen=True)
class Palette:
    background: tuple
    # Decoration behind the game.
    shape: tuple
    bar: tuple
    text: tuple
    dim: tuple


# Only the balls and their paint are saturated, so every tone here stays close to gray.
PALETTES = (
    # Ink
    Palette((13, 15, 19), (26, 29, 35), (238, 236, 228), (226, 225, 219), (143, 147, 154)),
    # Moss
    Palette((18, 24, 19), (31, 39, 32), (232, 238, 222), (220, 227, 211), (146, 157, 143)),
    # Umber
    Palette((27, 20, 15), (42, 33, 26), (245, 233, 214), (234, 222, 203), (166, 151, 135)),
    # Fog
    Palette((30, 34, 39), (42, 47, 53), (242, 245, 247), (229, 233, 236), (163, 170, 177)),
    # Brine
    Palette((9, 24, 27), (18, 38, 42), (223, 239, 236), (210, 227, 224), (131, 155, 156)),
    # Rust
    Palette((28, 17, 17), (44, 29, 28), (246, 230, 223), (235, 218, 211), (168, 146, 141)),
)


def paletteFor(wave):
    return PALETTES[(wave-1) % len(PALETTES)]


def mix(start, end, share):
    """Blend two colors. Whole numbers keep the result usable as a cache key."""
    return tuple(round(a+(b-a)*share) for a, b in zip(start, end))


def blend(start, end, share):
    """Blend two palettes."""
    return Palette(*(mix(a, b, share) for a, b in zip(astuple(start), astuple(end))))
