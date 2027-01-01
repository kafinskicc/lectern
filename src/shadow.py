from fontTools.colorLib.builder import populateCOLRv0
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, flagOnCurve, table__g_l_y_f
from fontTools.ttLib.tables.otTables import CompositeMode, PaintFormat

from characters import PIXEL

TEXT_COLOR = 0xFFFF
DARKENING = 0
BLACK_THAT_LEAVES_A_QUARTER = (0, 0, 0, 192 / 255)
FOREGROUND = (PaintFormat.PaintSolid, TEXT_COLOR, 1)
SWATCH = "shadow.swatch"


def add_shadow(builder: FontBuilder, offsets: dict[str, int]) -> None:
    glyphs, metrics = builder.font["glyf"], builder.font["hmtx"]
    fallback = {}
    for name, offset in offsets.items():
        shadow = f"{name}.shadow"
        width, left = metrics[name]
        reserve_shadow_bounds(glyphs[name], offset)
        glyphs[shadow] = draw_shadow(name, glyphs, offset)
        metrics[shadow] = (width, left + offset)
        fallback[name] = [(shadow, TEXT_COLOR), (shadow, DARKENING), (name, TEXT_COLOR)]
    glyphs[SWATCH] = draw_swatch()
    metrics[SWATCH] = (0, 0)
    builder.setupGlyphOrder(list(glyphs.keys()))
    builder.calcGlyphBounds()
    fill = shadow_fill([glyphs[name] for name in offsets])
    paints = {
        name: (
            PaintFormat.PaintColrLayers,
            [
                (PaintFormat.PaintGlyph, fill, f"{name}.shadow"),
                (PaintFormat.PaintGlyph, FOREGROUND, name),
            ],
        )
        for name in offsets
    }
    builder.setupCOLR(paints, allowLayerReuse=False)
    populateCOLRv0(
        builder.font["COLR"].table, fallback, builder.font.getReverseGlyphMap()
    )
    builder.setupCPAL([[BLACK_THAT_LEAVES_A_QUARTER]])


def draw_swatch() -> Glyph:
    pen = TTGlyphPen(None)
    pen.moveTo((0, 0))
    pen.lineTo((0, PIXEL))
    pen.lineTo((PIXEL, PIXEL))
    pen.lineTo((PIXEL, 0))
    pen.closePath()
    return pen.glyph()


def shadow_fill(shapes: list[Glyph]) -> tuple:
    left = min(g.xMin for g in shapes) - PIXEL
    bottom = min(g.yMin for g in shapes) - PIXEL
    width = max(g.xMax for g in shapes) + PIXEL - left
    height = max(g.yMax for g in shapes) + PIXEL - bottom
    transform = (width / PIXEL, 0, 0, height / PIXEL, left, bottom)
    swatch = (PaintFormat.PaintGlyph, FOREGROUND, SWATCH)
    return (
        PaintFormat.PaintComposite,
        (PaintFormat.PaintSolid, DARKENING, 1),
        CompositeMode.SRC_ATOP,
        (PaintFormat.PaintTransform, swatch, transform),
    )


def reserve_shadow_bounds(glyph: Glyph, offset: int) -> None:
    glyph.endPtsOfContours.append(len(glyph.coordinates))
    glyph.coordinates.append((glyph.xMax + offset, glyph.yMin - offset))
    glyph.flags.append(flagOnCurve)
    glyph.numberOfContours += 1


def draw_shadow(name: str, glyphs: table__g_l_y_f, offset: int) -> Glyph:
    pen = TTGlyphPen(glyphs)
    pen.addComponent(name, (1, 0, 0, 1, offset, -offset))
    return pen.glyph()
