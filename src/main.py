from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import characters
import font
import minecraft
import uniform
from pack import export_style, write_stylesheet

FAMILIES = {
    "minecraft:default": "Lectern",
    "minecraft:alt": "Lectern Enchanting",
    "minecraft:illageralt": "Lectern Illager",
}


def main() -> None:
    parser = ArgumentParser(
        description="Build Lectern desktop and web fonts from the latest Minecraft Java Edition release."
    )
    parser.add_argument(
        "--uniform", action="store_true", help="Also build the Unicode pack"
    )
    args = parser.parse_args()
    release = minecraft.latest_release()
    version = release["id"]
    client_url = release["downloads"]["client"]["url"]
    output = Path("fonts")
    css = []
    with ZipFile(BytesIO(minecraft.download(client_url))) as game:
        for resource, family in FAMILIES.items():
            drawn = characters.read_font(game, resource)
            if resource == "minecraft:default":
                drawn.setdefault(
                    "\N{NO-BREAK SPACE}", characters.Character(set(), 10, oversample=2)
                )
            ordered = sorted(drawn.items())
            for style in font.STYLES:
                css.append(export_style(output, family, ordered, style, version))
        spaces = characters.read_font(game, "minecraft:include/space")
    write_stylesheet(output / "webfonts/lectern.css", css)
    if args.uniform:
        uniform.build(output / "uniform", release, spaces)
    print(f"Lectern {version}")


if __name__ == "__main__":
    main()
