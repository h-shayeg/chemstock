"""Render the app and installer icons from their SVG sources.

    pip install cairosvg pillow
    python packaging/render_icons.py

Sources: desktop/src-tauri/icons/source/app.svg (the app: Start menu, taskbar,
window) and installer.svg (the setup .exe). Their letters are outlines, so no
font is needed. Writes the PNG and ICO files that tauri.conf.json lists.
"""

import io
from pathlib import Path

import cairosvg
from PIL import Image

ICONS = Path(__file__).resolve().parent.parent / "desktop" / "src-tauri" / "icons"
ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]


def render(svg: Path, size: int) -> Image.Image:
    png = cairosvg.svg2png(url=str(svg), output_width=size, output_height=size)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def write_ico(svg: Path, target: Path) -> None:
    # Every size drawn from the vector source: sharp at 16 px as at 256 px.
    images = [render(svg, size) for size in ICO_SIZES]
    images[-1].save(
        target, sizes=[(s, s) for s in ICO_SIZES], append_images=images[:-1]
    )


def main() -> None:
    app = ICONS / "source" / "app.svg"
    for name, size in [
        ("32x32.png", 32),
        ("128x128.png", 128),
        ("128x128@2x.png", 256),
        ("icon.png", 512),
    ]:
        render(app, size).save(ICONS / name)
    write_ico(app, ICONS / "icon.ico")
    write_ico(ICONS / "source" / "installer.svg", ICONS / "installer.ico")
    print(f"Icons written to {ICONS}")


if __name__ == "__main__":
    main()
