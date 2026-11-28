"""Generate transparent PNG master and multi-resolution Windows ICO from the owner's logo."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image


def build_app_icons(src_png: Path, out_png: Path, out_ico: Path) -> None:
    if not src_png.exists():
        raise FileNotFoundError(f"Logo artwork not found: {src_png}")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_ico.parent.mkdir(parents=True, exist_ok=True)

    img = Image.open(src_png).convert("RGBA")
    pixels = img.load()
    w, h = img.size

    # Convert near-pure-white background outside the teal speech bubble to transparent
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if r > 244 and g > 244 and b > 244:
                pixels[x, y] = (r, g, b, 0)

    # Crop tight transparent borders with small padding and square-pad cleanly
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    side = max(img.size)
    pad = int(side * 0.06)
    canvas_size = side + 2 * pad
    master = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    offset = ((canvas_size - img.width) // 2, (canvas_size - img.height) // 2)
    master.paste(img, offset, img)

    master_512 = master.resize((512, 512), Image.Resampling.LANCZOS)
    master_512.save(out_png, format="PNG")

    ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master_512.save(out_ico, format="ICO", sizes=ico_sizes)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    src_png = root / "Teal speech bubble open-book icon.png"
    out_png = root / "assets" / "app_logo.png"
    out_ico = root / "assets" / "app_icon.ico"
    build_app_icons(src_png, out_png, out_ico)
    print(f"Built icons: {out_png} and {out_ico}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
