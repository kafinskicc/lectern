import json
import os
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from io import BytesIO
from itertools import batched, product
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile

from fontTools.unicodedata import block
from PIL import Image

import font
import minecraft
from characters import Character, Characters
from pack import export_style, write_stylesheet

CREDITS = {
    "copyright": "Derived from GNU Unifont by the GNU Unifont contributors.",
    "licenseDescription": "SIL Open Font License 1.1 and GNU GPL v2 or later with the GNU font embedding exception.",
    "licenseInfoURL": "https://unifoundry.com/unifont/index.html",
}
MAX_LAYER_RECORDS = 0xFFFF
LAYERS_PER_GLYPH = 3
GLYPHS_PER_PART = MAX_LAYER_RECORDS // LAYERS_PER_GLYPH - 1


class Part(NamedTuple):
    family: str
    suffix: str
    lines: tuple[tuple[int, bytes], ...]
    overrides: list[dict]

    def unicode_range(self) -> str:
        ranges = []
        start = end = self.lines[0][0]
        for code, _ in self.lines:
            if code > end + 1 and block(chr(code)) != block(chr(end)):
                ranges.append((start, end))
                start = code
            end = code
        ranges.append((start, end))
        return ", ".join(
            f"U+{first:X}-{last:X}" if first != last else f"U+{first:X}"
            for first, last in ranges
        )


def read_hex(archive: ZipFile) -> Iterator[tuple[int, bytes]]:
    for name in archive.namelist():
        if name.endswith(".hex"):
            for line in archive.read(name).splitlines():
                code, bitmap = line.split(b":")
                yield int(code, 16), bytes.fromhex(bitmap)


def decode(bitmap: bytes, bounds: tuple[int, int] | None) -> Character:
    height = 16
    width = len(bitmap) * 8 // height
    image = Image.frombytes("1", (width, height), bitmap)
    if bounds is None:
        left, _, right, _ = image.getbbox() or (0, 0, width, height)
    else:
        left, right = bounds
    cropped = image.crop((left, 0, right, height))
    pixels = {
        (i % cropped.width, 13 - i // cropped.width)
        for i, on in enumerate(cropped.get_flattened_data())
        if on
    }
    advance = cropped.width // 2 + 1
    return Character(pixels, advance * 2, oversample=2)


def decode_part(part: Part, spaces: Characters) -> Iterator[tuple[str, Character]]:
    bitmaps = {chr(code): bitmap for code, bitmap in part.lines}
    for char in sorted(bitmaps.keys() | spaces.keys()):
        if char in spaces:
            yield char, spaces[char]
            continue
        bounds = next(
            (
                (r["left"], r["right"] + 1)
                for r in part.overrides
                if r["from"] <= char <= r["to"]
            ),
            None,
        )
        yield char, decode(bitmaps[char], bounds)


def export_part(
    job: tuple[Part, font.Style], *, output: Path, version: str, spaces: Characters
) -> tuple[str, str]:
    part, style = job
    return export_style(
        output,
        part.family,
        decode_part(part, spaces),
        style,
        version,
        credits=CREDITS,
        part=part.suffix,
        unicode_range=part.unicode_range(),
    )


def build(output: Path, release: dict, spaces: Characters) -> None:
    index = json.loads(minecraft.download(release["assetIndex"]["url"]))["objects"]

    def asset(name: str) -> bytes:
        digest = index[name.replace(":", "/")]["hash"]
        return minecraft.download(
            f"https://resources.download.minecraft.net/{digest[:2]}/{digest}"
        )

    output.mkdir(parents=True, exist_ok=True)
    parts = []
    for resource in ("unifont", "unifont_pua"):
        config = json.loads(asset(f"minecraft:font/include/{resource}.json"))
        for provider in config["providers"]:
            family = "Lectern Uniform"
            if provider.get("filter", {}).get("jp"):
                family += " JP"
            elif resource == "unifont_pua":
                family += " PUA"
            with ZipFile(BytesIO(asset(provider["hex_file"]))) as archive:
                if not parts:
                    (output / "Unifont-LICENSE.txt").write_bytes(
                        archive.read("LICENSE.txt")
                    )
                lines = sorted(read_hex(archive))
            for i, batch in enumerate(batched(lines, GLYPHS_PER_PART)):
                parts.append(
                    Part(
                        family,
                        f" {i + 1}" if i else "",
                        batch,
                        provider.get("size_overrides", []),
                    )
                )
    export = partial(export_part, output=output, version=release["id"], spaces=spaces)
    jobs = list(product(parts, font.STYLES))
    with ProcessPoolExecutor(
        max_workers=min(len(jobs), os.process_cpu_count() or 1)
    ) as workers:
        write_stylesheet(output / "webfonts/uniform.css", workers.map(export, jobs))
