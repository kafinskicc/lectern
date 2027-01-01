from fractions import Fraction

from fontTools.pens.ttGlyphPen import TTGlyphPen
lazy from fontTools.ttLib.tables._g_l_y_f import Glyph

from characters import Character, Point

type Side = tuple[Point, Point]

HEIGHT_THAT_SLANTING_KEEPS_IN_PLACE = 3


def embolden(character: Character) -> Character:
    shifted = {(x + 1, y) for x, y in character.pixels}
    return Character(
        character.pixels | shifted, character.width + 1, character.oversample
    )


def draw(character: Character, slant: Fraction) -> Glyph:
    pen = TTGlyphPen(None)
    step = character.step
    shear = int(slant * step)
    pivot = HEIGHT_THAT_SLANTING_KEEPS_IN_PLACE * character.oversample
    for outline in trace(character.pixels):
        first, *others = [
            (x * step + (y - pivot) * shear, y * step) for x, y in outline
        ]
        pen.moveTo(first)
        for corner in others:
            pen.lineTo(corner)
        pen.closePath()
    return pen.glyph()


def trace(pixels: set[Point]) -> list[list[Point]]:
    untraced: set[Side] = set()
    for x, y in pixels:
        if (x - 1, y) not in pixels:
            untraced.add(((x, y), (x, y + 1)))
        if (x, y + 1) not in pixels:
            untraced.add(((x, y + 1), (x + 1, y + 1)))
        if (x + 1, y) not in pixels:
            untraced.add(((x + 1, y + 1), (x + 1, y)))
        if (x, y - 1) not in pixels:
            untraced.add(((x + 1, y), (x, y)))
    outlines = []
    while untraced:
        side = min(untraced)
        path = []
        while side in untraced:
            untraced.remove(side)
            path.append(side[0])
            side = following(side, untraced)
        outlines.append(without_straight_corners(path))
    return outlines


def following(side: Side, untraced: set[Side]) -> Side | None:
    (start_x, start_y), (x, y) = side
    right, up = x - start_x, y - start_y
    onto_diagonal_pixel = (x - up, y + right)
    straight_ahead = (x + right, y + up)
    around_same_pixel = (x + up, y - right)
    for end in [onto_diagonal_pixel, straight_ahead, around_same_pixel]:
        if ((x, y), end) in untraced:
            return (x, y), end
    return None


def without_straight_corners(path: list[Point]) -> list[Point]:
    around = zip(path[-1:] + path[:-1], path, path[1:] + path[:1], strict=True)
    return [
        corner
        for before, corner, after in around
        if before[0] != after[0] and before[1] != after[1]
    ]
