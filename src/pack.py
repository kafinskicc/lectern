from collections.abc import Iterable
from itertools import batched
from pathlib import Path

from fontTools.ttLib.woff2 import compress

import font
from characters import Character
from shadow import add_shadow


def export_style(
    output: Path,
    family: str,
    characters: Iterable[tuple[str, Character]],
    style: font.Style,
    version: str,
    *,
    credits: dict[str, str] = font.MINECRAFT,
    part: str = "",
    unicode_range: str = "",
) -> tuple[str, str]:
    (output / "ttf").mkdir(parents=True, exist_ok=True)
    (output / "webfonts").mkdir(exist_ok=True)
    builder, offsets = font.build_style(characters, style)
    coverage = f"  unicode-range: {unicode_range};\n" if unicode_range else ""

    def save(css_name: str) -> str:
        name = css_name + part
        font.add_names(builder, name, style.name, version, credits)
        font.add_metrics(builder, style)
        file = font.file_name(name, style.name)
        ttf = output / "ttf" / f"{file}.ttf"
        builder.font.save(ttf)
        compress(ttf, output / "webfonts" / f"{file}.woff2")
        return (
            "@font-face {\n"
            f'  font-family: "{css_name}";\n'
            f'  src: url("./{file}.woff2") format("woff2");\n'
            f"  font-weight: {style.weight};\n"
            f"  font-style: {'italic' if style.slant else 'normal'};\n"
            f"{coverage}"
            "}\n"
        )

    plain = save(family)
    add_shadow(builder, offsets)
    return plain, save(f"{family} Shadow")


def write_stylesheet(path: Path, styles: Iterable[tuple[str, str]]) -> None:
    rules = []
    for family in batched(styles, len(font.STYLES), strict=True):
        plain, shadow = zip(*family, strict=True)
        rules.extend(plain)
        rules.extend(shadow)
    path.write_text("\n".join(rules))
