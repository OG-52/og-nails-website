#!/usr/bin/env python3
"""Erzeugt das OG-Nails-Logo — Wortmarke „OG“ mit goldenem Glanzpunkt über „— NAILS —“.

    python3 tools/build-logo.py        # benötigt: pip install fonttools brotli skia-pathops pillow numpy

Die Buchstaben werden aus den selbst gehosteten Schriften (assets/fonts) in Pfade umgewandelt,
damit das Logo überall gleich aussieht — auch dort, wo die Schrift nicht geladen ist
(Favicon, Profilbild, Druck). Ergebnis:

  assets/logo/og-nails-logo.svg, -hell.svg         Wortmarke für helle bzw. dunkle Flächen
  assets/logo/og-nails-logo-dunkel.png, -hell.png  dasselbe als PNG, transparent, 1600 px breit
  assets/logo/og-nails-profilbild.png              1080 × 1080 für Instagram, Facebook, WhatsApp
  assets/favicon.svg, assets/apple-touch-icon.png
  Symbole #og-wordmark und #og-mono in index.html, impressum.html, datenschutz.html

Danach tools/build-ru.py laufen lassen, damit die russische Seite das neue Logo bekommt.
"""
import re
import sys
from pathlib import Path

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / 'assets' / 'fonts'
LOGO_DIR = ROOT / 'assets' / 'logo'
HTML_PAGES = ('index.html', 'impressum.html', 'datenschutz.html')

INK = '#1b1410'
LIGHT = '#f4ece4'
CHAMPAGNE = '#e2c9a0'
GOLD = '#c9a25e'
CREAM = '#faf6f1'

# Proportionen nach Entwurf 4 der Logo-Vorschläge (Einheiten frei, nur das Verhältnis zählt).
# „NAILS“ ist gut 1,5× größer als im Entwurf, sonst schrumpft es im Handy-Header (≈ 46 px hoch) zu einer Punktreihe.
OG_SIZE, OG_TRACKING = 120, -2
NAILS_SIZE, NAILS_TRACKING = 22, 22 * 0.42
NAILS_GAP = 22            # Abstand Grundlinie „OG“ → Oberkante „NAILS“
RULE_GAP, RULE_LEN, RULE_WEIGHT = 13, 34, 2.0
SPARK_RADIUS = 15
SPARK_WAIST = 0.27        # Innenecken des Glanzpunkts, Anteil vom Radius
MONO_TRACKING = -4.3

PNG_SUPERSAMPLE = 3
CURVE_STEPS = 12


def instance(file, weight):
    # Variable Fonts setzen Buchstaben aus überlappenden Konturen zusammen; ohne REMOVE zeigt das „A“ feine Nähte
    return instantiateVariableFont(TTFont(FONTS / file), {'wght': weight}, overlap=OverlapMode.REMOVE)


def glyph_run(font, text, size, x=0.0, baseline=0.0, tracking=0.0):
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = size / font['head'].unitsPerEm
    rec = RecordingPen()
    for i, ch in enumerate(text):
        name = cmap[ord(ch)]
        glyphs[name].draw(TransformPen(rec, (scale, 0, 0, -scale, x, baseline)))
        x += font['hmtx'][name][0] * scale + (tracking if i < len(text) - 1 else 0)
    return rec


def bounds(*recs):
    pen = BoundsPen(None)
    for rec in recs:
        rec.replay(pen)
    return pen.bounds


def sparkle(cx, cy, r):
    k = r * SPARK_WAIST
    points = [(0, -r), (k, -k), (r, 0), (k, k), (0, r), (-k, k), (-r, 0), (-k, -k)]
    rec = RecordingPen()
    rec.moveTo((cx + points[0][0], cy + points[0][1]))
    for dx, dy in points[1:]:
        rec.lineTo((cx + dx, cy + dy))
    rec.closePath()
    return rec


def rect(x0, y0, x1, y1):
    rec = RecordingPen()
    rec.moveTo((x0, y0))
    rec.lineTo((x1, y0))
    rec.lineTo((x1, y1))
    rec.lineTo((x0, y1))
    rec.closePath()
    return rec


def centered_run(font, text, size, cx, baseline, tracking):
    probe = bounds(glyph_run(font, text, size, tracking=tracking))
    return glyph_run(font, text, size, cx - (probe[0] + probe[2]) / 2, baseline, tracking)


def wordmark(serif, sans):
    """Elemente der Wortmarke als Liste (Pfad, Rolle); Rolle 'ink' oder 'spark'."""
    og = glyph_run(serif, 'OG', OG_SIZE, tracking=OG_TRACKING)
    ox0, oy0, ox1, _ = bounds(og)
    cx = (ox0 + ox1) / 2
    cap = -bounds(glyph_run(sans, 'N', NAILS_SIZE))[1]
    nails = centered_run(sans, 'NAILS', NAILS_SIZE, cx, NAILS_GAP + cap, NAILS_TRACKING)
    nx0, _, nx1, _ = bounds(nails)
    mid = NAILS_GAP + cap / 2
    half = RULE_WEIGHT / 2
    left = rect(nx0 - RULE_GAP - RULE_LEN, mid - half, nx0 - RULE_GAP, mid + half)
    right = rect(nx1 + RULE_GAP, mid - half, nx1 + RULE_GAP + RULE_LEN, mid + half)
    spark = sparkle(ox1 + SPARK_RADIUS * 0.7, oy0 - SPARK_RADIUS * 0.35, SPARK_RADIUS)
    return [(og, 'ink'), (nails, 'ink'), (left, 'ink'), (right, 'ink'), (spark, 'spark')]


def monogram(serif):
    og = glyph_run(serif, 'OG', OG_SIZE, tracking=MONO_TRACKING)
    ox0, oy0, ox1, _ = bounds(og)
    spark = sparkle(ox1 - SPARK_RADIUS * 0.65, oy0 - SPARK_RADIUS * 1.15, SPARK_RADIUS)
    return [(og, 'ink'), (spark, 'spark')]


def viewbox(elements, pad):
    x0, y0, x1, y1 = bounds(*(rec for rec, _ in elements))
    return (x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad)


def square_box(elements, ink_share):
    """Quadratischer Ausschnitt um alle Elemente, in dem „OG“ (das erste Element) ink_share der Breite einnimmt."""
    ox0, _, ox1, _ = bounds(elements[0][0])
    x0, y0, x1, y1 = bounds(*(rec for rec, _ in elements))
    side = (ox1 - ox0) / ink_share
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (cx - side / 2, cy - side / 2, side, side)


def num(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s


def path_data(rec):
    pen = SVGPathPen(None, ntos=num)
    rec.replay(pen)
    return pen.getCommands()


def svg_paths(elements, fills):
    return ''.join(f'<path d="{path_data(rec)}" {fills[role]}/>' for rec, role in elements)


def vb_attr(vb):
    return ' '.join(num(v) for v in vb)


def svg_file(elements, vb, ink, spark, bg=None, radius=0):
    x, y, w, h = vb
    back = f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(radius)}" fill="{bg}"/>' if bg else ''
    body = svg_paths(elements, {'ink': f'fill="{ink}"', 'spark': f'fill="{spark}"'})
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb_attr(vb)}" role="img" aria-label="OG Nails">'
            f'<title>OG Nails</title>{back}{body}</svg>\n')


def symbol(sym_id, elements, vb):
    body = svg_paths(elements, {'ink': 'fill="currentColor"', 'spark': 'style="fill:var(--mark-spark,#c9a25e)"'})
    return f'<symbol id="{sym_id}" viewBox="{vb_attr(vb)}">{body}</symbol>'


class FlattenPen(BasePen):
    """Zerlegt Kurven in Polygone für die PNG-Ausgabe."""

    def __init__(self):
        super().__init__(None)
        self.contours = []
        self.current = []

    def _moveTo(self, pt):
        self.current = [pt]

    def _lineTo(self, pt):
        self.current.append(pt)

    def _curveToOne(self, p1, p2, p3):
        (x0, y0) = self.current[-1]
        for i in range(1, CURVE_STEPS + 1):
            t = i / CURVE_STEPS
            u = 1 - t
            self.current.append((u**3 * x0 + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                                 u**3 * y0 + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))

    def _qCurveToOne(self, p1, p2):
        (x0, y0) = self.current[-1]
        for i in range(1, CURVE_STEPS + 1):
            t = i / CURVE_STEPS
            u = 1 - t
            self.current.append((u * u * x0 + 2 * u * t * p1[0] + t * t * p2[0],
                                 u * u * y0 + 2 * u * t * p1[1] + t * t * p2[1]))

    def _closePath(self):
        if len(self.current) > 2:
            self.contours.append(self.current)
        self.current = []

    _endPath = _closePath


def coverage(rec, vb, size):
    """Deckungsmaske nach der Nonzero-Regel (Buchstaben-Innenräume bleiben frei)."""
    x0, y0, w, h = vb
    big = (size[0] * PNG_SUPERSAMPLE, size[1] * PNG_SUPERSAMPLE)
    sx, sy = big[0] / w, big[1] / h
    pen = FlattenPen()
    rec.replay(pen)
    winding = np.zeros((big[1], big[0]), np.int16)
    for contour in pen.contours:
        pts = [((x - x0) * sx, (y - y0) * sy) for x, y in contour]
        area = sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]))
        mask = Image.new('L', big, 0)
        ImageDraw.Draw(mask).polygon(pts, fill=1)
        winding += np.asarray(mask, np.int16) * (1 if area > 0 else -1)
    return Image.fromarray(((winding != 0) * 255).astype(np.uint8)).resize(size, Image.LANCZOS)


def png_file(elements, vb, width, ink, spark, bg=None):
    size = (width, round(width * vb[3] / vb[2]))
    img = Image.new('RGBA', size, bg or (0, 0, 0, 0))
    colors = {'ink': ink, 'spark': spark}
    for rec, role in elements:
        layer = Image.new('RGBA', size, colors[role])
        layer.putalpha(coverage(rec, vb, size))
        img = Image.alpha_composite(img, layer)
    return img if bg is None else img.convert('RGB')


def replace_symbols(page, symbols, wordmark_box):
    html = (ROOT / page).read_text(encoding='utf-8')
    for sym_id, markup in symbols.items():
        pattern = re.compile(rf'<symbol id="{sym_id}"[^>]*>.*?</symbol>', re.S)
        html, count = pattern.subn(lambda _: markup, html)
        if count != 1:
            sys.exit(f'{page}: <symbol id="{sym_id}"> {count}× gefunden, erwartet 1×')
    # Die einbindenden <svg class="wm"> brauchen das Seitenverhältnis, damit CSS nur die Höhe setzen muss
    html, count = re.subn(r'(<svg class="wm"[^>]*? viewBox=")[^"]*"', rf'\g<1>0 0 {wordmark_box}"', html)
    if count == 0:
        sys.exit(f'{page}: kein <svg class="wm" viewBox="…"> gefunden')
    (ROOT / page).write_text(html, encoding='utf-8')


def main():
    serif500, serif600 = instance('cormorant-garamond.woff2', 500), instance('cormorant-garamond.woff2', 600)
    sans700 = instance('manrope.woff2', 700)
    mark = wordmark(serif500, sans700)
    mono = monogram(serif600)
    # Für 16–32 px kräftiger und größer, sonst verschwinden die Haarstriche der Cormorant
    icon = monogram(instance('cormorant-garamond.woff2', 700))
    mark_vb = viewbox(mark, pad=2)
    mono_vb = square_box(mono, ink_share=0.8)

    LOGO_DIR.mkdir(exist_ok=True)
    (LOGO_DIR / 'og-nails-logo.svg').write_text(svg_file(mark, mark_vb, INK, GOLD), encoding='utf-8')
    (LOGO_DIR / 'og-nails-logo-hell.svg').write_text(svg_file(mark, mark_vb, LIGHT, GOLD), encoding='utf-8')
    png_file(mark, viewbox(mark, pad=10), 1600, INK, GOLD).save(LOGO_DIR / 'og-nails-logo-dunkel.png', optimize=True)
    png_file(mark, viewbox(mark, pad=10), 1600, LIGHT, GOLD).save(LOGO_DIR / 'og-nails-logo-hell.png', optimize=True)
    # Profilbilder werden rund beschnitten: „OG“ bleibt mit 56 % Breite sicher im Kreis
    png_file(mono, square_box(mono, 0.56), 1080, CHAMPAGNE, GOLD, INK).save(LOGO_DIR / 'og-nails-profilbild.png', optimize=True)
    png_file(icon, square_box(icon, 0.7), 180, CHAMPAGNE, GOLD, INK).save(ROOT / 'assets' / 'apple-touch-icon.png', optimize=True)
    fav_vb = square_box(icon, 0.86)
    (ROOT / 'assets' / 'favicon.svg').write_text(svg_file(icon, fav_vb, INK, GOLD, CREAM, radius=fav_vb[2] * 0.22), encoding='utf-8')

    symbols = {'og-wordmark': symbol('og-wordmark', mark, mark_vb), 'og-mono': symbol('og-mono', mono, mono_vb)}
    for page in HTML_PAGES:
        replace_symbols(page, symbols, f'{num(mark_vb[2])} {num(mark_vb[3])}')
    ratio = mark_vb[2] / mark_vb[3]
    print(f'Logo erzeugt · Wortmarke {num(mark_vb[2])}×{num(mark_vb[3])} (Seitenverhältnis {ratio:.3f}) · '
          f'Symbole in {", ".join(HTML_PAGES)} ersetzt — jetzt tools/build-ru.py ausführen')


if __name__ == '__main__':
    main()
