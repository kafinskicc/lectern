# Lectern

Lectern recreates the pixel fonts from Minecraft Java Edition for desktop apps (TTF) and websites (WOFF2).

| Download | Font family | Character support |
| --- | --- | --- |
| [Lectern.zip](../../releases/latest/download/Lectern.zip) | Lectern | The default font for menus and chat, including Polish letters. |
| | Lectern Enchanting | Uppercase and lowercase letters (`A-Z`, `a-z`) produce the same enchanting table symbols. |
| | Lectern Illager | The Illager alphabet (`A-Z` and `a-z`), digits and `! , - . ?` |
| [Lectern-Uniform.zip](../../releases/latest/download/Lectern-Uniform.zip) | Lectern Uniform | Unicode characters for many writing systems, including kana and kanji. |
| | Lectern Uniform JP | Japanese variants of selected characters. |
| | Lectern Uniform PUA | Characters in the Unicode Private Use Areas. |

Every family comes in Regular, Bold, Italic and Bold Italic. The `Shadow` versions add a built-in shadow without changing the width of your text.

## Desktop

Extract `Lectern.zip` and install `ttf/Lectern-Regular.ttf`. Choose **Lectern** in your app's font menu. For a shadow, install `ttf/LecternShadow-Regular.ttf` and choose **Lectern Shadow**.

For **Lectern Uniform**, open `ttf/` in `Lectern-Uniform.zip`. Each file covers a different set of characters. Install the unnumbered file and every numbered part of your chosen style. Your app lists them separately as `Lectern Uniform`, `Lectern Uniform 2` and so on.

For Japanese, install **Lectern Uniform JP** as well. If your app supports font fallbacks, put JP first for Japanese forms of kanji (日本語) and Uniform next for kana (こんにちは).

## Web

Copy the entire `webfonts/` folder from `Lectern.zip` next to your HTML file. This example uses Lectern for the page and the enchanting table alphabet for the second line.

```html
<link rel="stylesheet" href="webfonts/lectern.css">

<style>
  body {
    font-family: Lectern, sans-serif;
    font-size: 24px;
    line-height: 1.625;
    color: #ffcc55;
    background: #1a1a1a;
  }

  .enchanting {
    font-family: "Lectern Enchanting Shadow", "Lectern Shadow", sans-serif;
  }
</style>

<p>Sharpness 5!</p>
<p class="enchanting">Sharpness 5!</p>
```

Only `Sharpness` should turn into symbols on the second line. Enchanting has no digits or punctuation, so the browser uses `Lectern Shadow` for `5!`.

If you still see letters instead of symbols on the second line, check that the browser can load `webfonts/lectern.css` and the `.woff2` files next to it.

### Unicode fallback

Extract `Lectern-Uniform.zip` into `uniform/` next to your HTML file and add this stylesheet:

```html
<link rel="stylesheet" href="uniform/webfonts/uniform.css">
```

Add these rules at the end of the `<style>` block above. The browser uses Uniform for characters Lectern lacks and loads the numbered files as needed. For text marked with `lang="ja"`, it tries JP first.

```css
body {
  font-family: Lectern, "Lectern Uniform", sans-serif;
}

:lang(ja) {
  font-family: "Lectern Uniform JP", "Lectern Uniform", sans-serif;
}
```

To use Uniform for the whole page, put `"Lectern Uniform"` first in the `body` rule.

Uniform lacks the shaping rules some scripts need to join letters or position combining marks.

## Rendering tips

- **Pixel size:** Use multiples of 8 device pixels for Lectern, Enchanting and Illager, or 16 for Uniform. For 64 device pixels, calculate the CSS size in JavaScript as `64 / window.devicePixelRatio`.
- **Line spacing:** `line-height: 1.125` matches the game. Try `1.625` for multiline text with accents or shadows.
- **Color:** The shadow follows the text color. To fade both together, set `opacity` on the text element rather than using a translucent color.
- **Compatibility:** Older COLRv0 renderers can show a light fringe on diagonal shadows. Use the plain family if your app doesn't support color fonts.

## Build from source

Use [uv](https://docs.astral.sh/uv/) to build from the latest Minecraft Java Edition release.

| Command | Output |
| --- | --- |
| `uv run src/main.py` | Lectern, Enchanting and Illager in `fonts/` |
| `uv run src/main.py --uniform` | Both packs in `fonts/` and `fonts/uniform/` |

## Licenses

The build scripts use the [MIT license](LICENSE). For Minecraft assets, see the [Minecraft EULA](https://www.minecraft.net/en-us/eula) and [Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines). The Uniform archive includes the [GNU Unifont](https://unifoundry.com/unifont/index.html) license in `Unifont-LICENSE.txt`.

> Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.
