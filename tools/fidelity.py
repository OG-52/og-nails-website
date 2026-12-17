#!/usr/bin/env python3
"""Prüft eine KI-Retusche gegen das Originalfoto: sind Hände und Nägel unverändert geblieben?

    python3 tools/fidelity.py assets/nails-07.jpg retusche.png vergleich.jpg

Schreibt einen Vergleichsbogen (Original | Retusche | Retusche mit rot markierten Strukturänderungen
in der Handpartie, Maske blau umrandet) und gibt drei Kennzahlen aus. Bei den 52 übernommenen Fotos lag
die Sättigung in der Handpartie bei ×0,93–1,01; deutlich darunter heißt „Nägel blasser“ → verwerfen.
Hand-SSIM und Anteil „geändert“ schwanken beim Hintergrundtausch stark (rund 0,6–0,99 bzw. 0–20 %), weil
die Hautmaske Ränder mitnimmt; sie zeigen nur, wo man hinschauen muss. Entscheidend ist der Bogen:
Rot darf nie auf einem Nagel liegen. Benötigt pillow und numpy (wie tools/build-logo.py).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ANALYSIS_PX = 384
SHEET_PANEL_PX = 560
CHANGED_BELOW_SSIM = 0.35
MIN_SAT_RATIO = 0.9
KERNEL = np.exp(-np.arange(-5, 6) ** 2 / (2 * 1.5 ** 2))
KERNEL /= KERNEL.sum()


def blur(x):
    x = np.apply_along_axis(lambda r: np.convolve(r, KERNEL, 'same'), 1, x)
    return np.apply_along_axis(lambda r: np.convolve(r, KERNEL, 'same'), 0, x)


def ssim_map(a, b):
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = blur(a), blur(b)
    va, vb, cov = blur(a * a) - ma * ma, blur(b * b) - mb * mb, blur(a * b) - ma * mb
    return ((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2))


def hand_mask(img):
    """Hautfarbe im Original (YCbCr), aufgeweitet, damit die Nägel mit drin sind."""
    ycc = np.asarray(img.convert('YCbCr'), dtype=float)
    y, cb, cr = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    skin = (cr > 135) & (cr < 180) & (cb > 80) & (cb < 135) & (y > 50)
    m = Image.fromarray((skin * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(5))
    return np.asarray(m) > 127


def chroma(img):
    lab = np.asarray(img.convert('LAB'), dtype=float)
    return np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)


def fit(img, size):
    """Mittig auf das Seitenverhältnis des Originals zuschneiden, dann skalieren (nie verzerren)."""
    tw, th = size
    w, h = img.size
    if w * th > h * tw:
        cw = round(h * tw / th)
        img = img.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, h))
    else:
        ch = round(w * th / tw)
        img = img.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch))
    return img.resize(size, Image.LANCZOS)


def measure(orig, new):
    size = (ANALYSIS_PX, round(ANALYSIS_PX * orig.height / orig.width))
    o, g = orig.resize(size, Image.LANCZOS), new.resize(size, Image.LANCZOS)
    mask = hand_mask(o)
    if not mask.any():
        raise SystemExit('Keine Hautfläche erkannt (sehr dunkle Haut, Handschuh oder extreme Nahaufnahme?) — '
                         'Retusche nur nach Augenschein beurteilen.')
    sm = ssim_map(np.asarray(o.convert('L'), float), np.asarray(g.convert('L'), float))
    metrics = {
        'hand_ssim': round(float(sm[mask].mean()), 3),
        'changed': round(float((sm[mask] < CHANGED_BELOW_SSIM).mean()), 3),
        'sat_ratio': round(float(chroma(g)[mask].mean() / max(chroma(o)[mask].mean(), 1e-6)), 3),
    }
    flagged = (sm < CHANGED_BELOW_SSIM) & mask
    over = np.asarray(g, dtype=float).copy()
    over[flagged] = over[flagged] * 0.35 + np.array([230, 30, 30]) * 0.65
    edge = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)) > 0
    over[edge] = [40, 120, 255]
    return metrics, Image.fromarray(over.astype(np.uint8))


def sheet(orig, new, overlay, metrics):
    w = SHEET_PANEL_PX
    h = round(w * orig.height / orig.width)
    out = Image.new('RGB', (w * 3 + 40, h + 50), (250, 246, 241))
    for i, im in enumerate([orig, new, overlay]):
        out.paste(im.resize((w, h), Image.LANCZOS), (10 + i * (w + 10), 40))
    ImageDraw.Draw(out).text((10, 12), 'ORIGINAL | RETUSCHE | Strukturänderung in der Hand (rot), Maske (blau)   '
                             f"Hand-SSIM {metrics['hand_ssim']}  geändert {metrics['changed']:.1%}  Sättigung ×{metrics['sat_ratio']}",
                             fill=(27, 20, 16))
    return out


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    orig_path, new_path, out_path = map(Path, sys.argv[1:])
    orig = Image.open(orig_path).convert('RGB')
    new = fit(Image.open(new_path).convert('RGB'), orig.size)
    metrics, overlay = measure(orig, new)
    sheet(orig, new, overlay, metrics).save(out_path, quality=85)
    print(f"Hand-SSIM {metrics['hand_ssim']} · geändert {metrics['changed']:.1%} · Sättigung ×{metrics['sat_ratio']} → {out_path}")
    if metrics['sat_ratio'] < MIN_SAT_RATIO:
        print('Nägel deutlich blasser als im Original: verwerfen.')


if __name__ == '__main__':
    main()
