#!/usr/bin/env python3
"""Übernimmt eine KI-Studiofassung (Nano Banana 3) eines Galerie-Fotos.

    python3 tools/studio.py assets/nails-07.jpg retusche.png [--box x0 y0 x1 y1 [--box-only]]

Das Original bleibt unangetastet. Die Retusche wird auf das Seitenverhältnis
des Originals zugeschnitten (das Modell liefert feste Formate wie 1:1, 4:3, 4:5),
optional auf einen Ausschnitt in Original-Pixeln (--box, z. B. um schwarze Balken
wegzulassen). Wurde schon der Ausschnitt statt des ganzen Originals retuschiert,
zeigt --box-only das an: dann wird nur auf das Seitenverhältnis der Box zugeschnitten.
Ergebnis: assets/studio/nails-XX.jpg und in assets/web/ 640/1080 WebP. Die Bild-Adressen in index.html bekommen eine neue ?v=-Nummer, sonst
zeigen Browser bis zu 30 Tage das alte Foto aus dem Cache (vercel.json).
Breite/Höhe für das <img> stehen in der Ausgabe; danach tools/build-ru.py.

Benötigt: pip install pillow; cwebp (brew install webp).
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STUDIO = ROOT / "assets" / "studio"
WEB = ROOT / "assets" / "web"
PAGE = ROOT / "index.html"
MASTER_WIDTH = 1080
WEB_WIDTHS = (640, 1080)
JPEG_QUALITY = 90
WEBP_QUALITY = "78"


def center_crop_to_aspect(im: Image.Image, aspect: float) -> Image.Image:
    w, h = im.size
    if w / h > aspect:
        new_w = round(h * aspect)
        left = (w - new_w) // 2
        return im.crop((left, 0, left + new_w, h))
    new_h = round(w / aspect)
    top = (h - new_h) // 2
    return im.crop((0, top, w, top + new_h))


def crop_like_original(ai: Image.Image, orig_size: tuple[int, int], box: tuple[int, int, int, int] | None,
                       box_only: bool = False) -> Image.Image:
    ow, oh = orig_size
    if box is None:
        return center_crop_to_aspect(ai, ow / oh)
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= ow and 0 <= y0 < y1 <= oh):
        raise SystemExit(f"--box {box} liegt nicht innerhalb des Originals {ow}x{oh}")
    if box_only:
        return center_crop_to_aspect(ai, (x1 - x0) / (y1 - y0))
    fitted = center_crop_to_aspect(ai, ow / oh)
    scale = fitted.width / ow
    return fitted.crop(tuple(round(v * scale) for v in box))


def encode_webp(master: Path, number: str) -> list[tuple[int, Path]]:
    if shutil.which("cwebp") is None:
        raise SystemExit("cwebp fehlt (brew install webp)")
    written = []
    for width in WEB_WIDTHS:
        out = WEB / f"nails-{number}-{width}.webp"
        subprocess.run(
            ["cwebp", "-quiet", "-q", WEBP_QUALITY, "-m", "6", "-metadata", "none",
             "-resize", str(width), "0", str(master), "-o", str(out)],
            check=True,
        )
        written.append((width, out))
    return written


def bump_version(number: str) -> int:
    page = PAGE.read_text(encoding="utf-8")
    pattern = re.compile(rf"(assets/web/nails-{number}-(?:640|1080)\.webp)(?:\?v=(\d+))?")
    versions = [int(m.group(2) or 1) for m in pattern.finditer(page)]
    if not versions:
        print(f"Hinweis: nails-{number} kommt in index.html nicht vor (neues Foto? .shot-Button ergänzen)")
        return 0
    version = max(versions) + 1
    PAGE.write_text(pattern.sub(rf"\g<1>?v={version}", page), encoding="utf-8")
    return version


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("original", type=Path, help="assets/nails-XX.jpg")
    parser.add_argument("retouch", type=Path, help="PNG/JPG aus Nano Banana 3")
    parser.add_argument("--box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                        help="Ausschnitt in Pixeln des Originals")
    parser.add_argument("--box-only", action="store_true",
                        help="die Retusche zeigt nur den --box-Ausschnitt (vorher zugeschnitten hochgeladen)")
    args = parser.parse_args()
    if args.box_only and not args.box:
        parser.error("--box-only braucht --box")

    match = re.fullmatch(r"nails-(\d{2})\.jpg", args.original.name)
    if not match:
        raise SystemExit("Original muss assets/nails-XX.jpg heißen")
    number = match.group(1)
    for path in (args.original, args.retouch):
        if not path.is_file():
            raise SystemExit(f"Datei fehlt: {path}")

    with Image.open(args.original) as orig, Image.open(args.retouch) as ai:
        cropped = crop_like_original(ai.convert("RGB"), orig.size, tuple(args.box) if args.box else None,
                                     args.box_only)

    if cropped.width < MASTER_WIDTH:
        print(f"Warnung: Retusche ist nach dem Zuschnitt nur {cropped.width} px breit, "
              f"die {MASTER_WIDTH}er-Fassung für die Großansicht wird hochskaliert und unscharf")
    width = min(MASTER_WIDTH, cropped.width)
    height = round(cropped.height * width / cropped.width)
    master_img = cropped.resize((width, height), Image.LANCZOS)

    STUDIO.mkdir(parents=True, exist_ok=True)
    master = STUDIO / f"nails-{number}.jpg"
    master_img.save(master, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)

    for _, out in encode_webp(master, number):
        with Image.open(out) as im:
            print(f"{out.relative_to(ROOT)}  {im.width}x{im.height}  {out.stat().st_size // 1024} KB")
    print(f"{master.relative_to(ROOT)}  {width}x{height}")
    version = bump_version(number)
    if version:
        print(f"index.html: nails-{number} jetzt ?v={version} — Breite/Höhe prüfen, dann python3 tools/build-ru.py")


if __name__ == "__main__":
    sys.exit(main())
