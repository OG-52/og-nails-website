#!/usr/bin/env python3
"""Bereitet ein Kundenfoto (z. B. von Facebook/Instagram) für die Galerie auf.

    python3 tools/retouch.py original.jpg assets/nails-55.jpg [fx fy]

Quadratischer Zuschnitt (fx/fy = Position des Ausschnitts, 0–1, Standard Mitte), 1080 px,
sanfte Tonwertspreizung nur auf der Helligkeit, leichte Klarheit und Schärfe.
Bewusst kein KI-Schritt: Nagelform, Farben und Design bleiben exakt wie fotografiert.
Benötigt Pillow und numpy (pip install pillow numpy). Danach die WebP-Varianten wie in
CLAUDE.md beschrieben mit cwebp erzeugen.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

SIZE = 1080
JPEG_QUALITY = 92
# Perzentile für die Tonwertspreizung; lo/hi-Grenzen verhindern, dass dunkle oder helle Fotos kippen
LO_PCT, HI_PCT = 0.4, 99.6
LO_MAX, HI_MIN = 18.0, 238.0
TONE_STRENGTH = 0.6


def square(im, fx=0.5, fy=0.5):
    w, h = im.size
    s = min(w, h)
    x = round((w - s) * fx)
    y = round((h - s) * fy)
    return im.crop((x, y, x + s, y + s))


def tone(im):
    a = np.asarray(im).astype(np.float32)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    lo, hi = np.percentile(lum, [LO_PCT, HI_PCT])
    lo, hi = min(lo, LO_MAX), max(hi, HI_MIN)
    stretched = (a - lo) * (255.0 / (hi - lo))
    out = a + (stretched - a) * TONE_STRENGTH
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def retouch(src, dst, fx=0.5, fy=0.5):
    im = Image.open(src).convert('RGB')
    im = square(im, fx, fy).resize((SIZE, SIZE), Image.LANCZOS)
    im = tone(im)
    im = im.filter(ImageFilter.UnsharpMask(radius=28, percent=10, threshold=0))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=65, threshold=2))
    im.save(dst, quality=JPEG_QUALITY, optimize=True, progressive=True)


def main(argv):
    if len(argv) not in (3, 5):
        sys.exit(__doc__)
    fx, fy = (float(argv[3]), float(argv[4])) if len(argv) == 5 else (0.5, 0.5)
    if not (0 <= fx <= 1 and 0 <= fy <= 1):
        sys.exit('fx und fy müssen zwischen 0 und 1 liegen')
    try:
        retouch(argv[1], argv[2], fx, fy)
    except (OSError, ValueError) as err:
        sys.exit(f'{argv[1]}: {err}')
    print(f'{argv[2]} geschrieben')


if __name__ == '__main__':
    main(sys.argv)
