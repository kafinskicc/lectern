from collections.abc import Iterable
from fractions import Fraction
from math import atan, degrees
from typing import NamedTuple

from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

from characters import PIXEL, Character, missing
from glyphs import draw, embolden

SOURCE = "Made from the font images in Minecraft Java Edition by Mojang AB."
NOTICE = (
    "Not an official Minecraft product. "
    "Not approved by or associated with Mojang or Microsoft. "
    "The Minecraft EULA and Usage Guidelines apply to this font."
)
EULA = "https://www.minecraft.net/en-us/eula"
MINECRAFT = {"copyright": SOURCE, "licenseDescription": NOTICE, "licenseInfoURL": EULA}

ASCENT, DESCENT = 7 * PIXEL, -2 * PIXEL
USE_TYPO_METRICS, REGULAR, BOLD, ITALIC = 1 << 7, 1 << 6, 1 << 5, 1 << 0


class Style(NamedTuple):
    name: str
    is_bold: bool
    slant: Fraction

    @property
    def weight(self) -> int:
        return 700 if self.is_bold else 400


STYLES = [
    Style("Regular", is_bold=False, slant=Fraction(0)),
    Style("Bold", is_bold=True, slant=Fraction(0)),
    Style("Italic", is_bold=False, slant=Fraction(1, 4)),
    Style("Bold Italic", is_bold=True, slant=Fraction(1, 4)),
]


def build_style(
    characters: Iterable[tuple[str, Character]], style: Style
) -> tuple[FontBuilder, dict[str, int]]:
    builder = FontBuilder(8 * PIXEL)
    names = {}
    glyphs, widths, offsets = {}, {}, {}

    def add_glyph(name: str, character: Character) -> None:
        styled = embolden(character) if style.is_bold else character
        glyphs[name] = draw(styled, style.slant)
        widths[name] = styled.width * styled.step
        if styled.pixels:
            offsets[name] = styled.step

    add_glyph(".notdef", missing())
    for char, character in characters:
        code = ord(char)
        names[code] = f"u{code:04X}"
        add_glyph(names[code], character)

    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(names)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(
        {name: (widths[name], glyph.xMin) for name, glyph in glyphs.items()}
    )
    add_smoothing(builder.font)
    turn_off_hinting(builder.font)
    return builder, offsets


def add_names(
    builder: FontBuilder,
    family: str,
    style: str,
    minecraft_version: str,
    credits: dict[str, str],
) -> None:
    major, minor, patch = [*map(int, minecraft_version.split(".")), 0][:3]
    revision = major + minor / 100 + patch / 10000
    builder.updateHead(fontRevision=revision)
    version = f"Version {revision:.4f}; Minecraft {minecraft_version}"
    ps_name = file_name(family, style)
    names = {
        **credits,
        "familyName": family,
        "styleName": style,
        "uniqueFontIdentifier": f"{version}; {ps_name}",
        "fullName": f"{family} {style}",
        "version": version,
        "psName": ps_name,
    }
    builder.setupNameTable(names, mac=False)


def add_metrics(builder: FontBuilder, style: Style) -> None:
    shapes = [
        glyph
        for glyph in builder.font["glyf"].glyphs.values()
        if glyph.numberOfContours
    ]
    is_italic = style.slant > 0
    style_flags = style.is_bold * BOLD | is_italic * ITALIC or REGULAR
    caret_run, caret_rise = style.slant.as_integer_ratio()
    builder.updateHead(macStyle=style.is_bold | is_italic << 1)
    builder.setupHorizontalHeader(
        ascent=ASCENT,
        descent=DESCENT,
        caretSlopeRise=caret_rise,
        caretSlopeRun=caret_run,
    )
    builder.setupOS2(
        version=4,
        usWeightClass=style.weight,
        fsSelection=USE_TYPO_METRICS | style_flags,
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        usWinAscent=max(glyph.yMax for glyph in shapes),
        usWinDescent=-min(glyph.yMin for glyph in shapes),
        sCapHeight=7 * PIXEL,
        sxHeight=5 * PIXEL,
        yStrikeoutPosition=7 * PIXEL // 2,
        yStrikeoutSize=PIXEL,
    )
    builder.font["OS/2"].recalcCodePageRanges(builder.font)
    builder.setupPost(
        keepGlyphNames=False,
        italicAngle=-degrees(atan(style.slant)),
        underlinePosition=-PIXEL,
        underlineThickness=PIXEL,
    )


def add_smoothing(font: TTFont) -> None:
    font["gasp"] = newTable("gasp")
    font["gasp"].gaspRange = {0xFFFF: 0xF}


def turn_off_hinting(font: TTFont) -> None:
    font["prep"] = newTable("prep")
    font["prep"].program = Program()
    font["prep"].program.fromAssembly(
        [
            "PUSHW[] 511",
            "SCANCTRL[]",
            "PUSHB[] 4",
            "SCANTYPE[]",
            "PUSHB[] 1 1",
            "INSTCTRL[]",
        ]
    )
    font["maxp"].maxStackElements = 2


def file_name(family: str, style: str) -> str:
    return f"{family}-{style}".replace(" ", "")
