import json
from io import BytesIO
from typing import Any, NamedTuple
from zipfile import ZipFile

from PIL import Image

PIXEL = 128

type Point = tuple[int, int]
type Characters = dict[str, Character]


class Character(NamedTuple):
    pixels: set[Point]
    width: int
    oversample: int = 1

    @property
    def step(self) -> int:
        return PIXEL // self.oversample


def read_font(game: ZipFile, name: str) -> Characters:
    characters: Characters = {}
    for provider in json.loads(game.read(path("font", f"{name}.json")))["providers"]:
        is_optional = any(provider.get("filter", {}).values())
        if is_optional:
            continue
        match provider["type"]:
            case "reference":
                provided = read_font(game, provider["id"])
            case "space":
                provided = {
                    character: Character(set(), width)
                    for character, width in provider["advances"].items()
                }
            case "bitmap":
                provided = read_image(game, provider)
            case kind:
                raise ValueError(f"{name} has characters of an unknown kind, {kind}")
        characters = provided | characters
    return characters


def read_image(game: ZipFile, provider: dict[str, Any]) -> Characters:
    image = Image.open(BytesIO(game.read(path("textures", provider["file"]))))
    opacity = image.convert("RGBA").getchannel("A")
    rows = provider["chars"]
    width, height = image.width // len(rows[0]), provider.get("height", 8)
    if any(len(row) != len(rows[0]) for row in rows) or image.size != (
        width * len(rows[0]),
        height * len(rows),
    ):
        raise ValueError(f"{provider['file']} is not an even grid of characters")
    characters = {}
    for row, line in enumerate(rows):
        for column, character in enumerate(line):
            if character == "\0":
                continue
            pixels = {
                (x, provider["ascent"] - 1 - y)
                for x in range(width)
                for y in range(height)
                if opacity.getpixel((column * width + x, row * height + y))
            }
            characters[character] = Character(
                pixels, max((x for x, _ in pixels), default=-1) + 2
            )
    return characters


def path(folder: str, name: str) -> str:
    namespace, _, file = name.rpartition(":")
    return f"assets/{namespace or 'minecraft'}/{folder}/{file}"


def missing() -> Character:
    box = {(x, y) for x in range(5) for y in range(-1, 7)}
    inside = {(x, y) for x in range(1, 4) for y in range(6)}
    return Character(box - inside, 6)
