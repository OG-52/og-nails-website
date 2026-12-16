#!/usr/bin/env python3
"""Erzeugt die WhatsApp-QR-Codes (nur auf dem Desktop sichtbar) aus js/site.js.

    python3 tools/build-qr.py          # benötigt: pip install segno

Telefonnummer (PHONE) und Startnachricht (STRINGS.de/ru.waDefault) stehen nur in js/site.js;
dieses Skript liest sie dort aus, damit QR-Code und WhatsApp-Links nie auseinanderlaufen.
"""
import re
import sys
from pathlib import Path
from urllib.parse import quote

import segno

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / 'js' / 'site.js'
INK = '#1c1511'
TARGETS = {
    'de': ('assets/qr-whatsapp.svg', 'QR-Code: WhatsApp-Chat mit OG Nails öffnen'),
    'ru': ('assets/qr-whatsapp-ru.svg', 'QR-код: открыть чат WhatsApp с OG Nails'),
}


def read_js():
    js = JS.read_text(encoding='utf-8')
    phone = re.search(r"const PHONE = '(\d+)';", js)
    if not phone:
        sys.exit('PHONE nicht in js/site.js gefunden')
    messages = {}
    for lang in TARGETS:
        block = re.search(rf'\n  {lang}: \{{(.*?)\n  \}}', js, re.S)
        msg = block and re.search(r"waDefault: '([^']+)'", block.group(1))
        if not msg:
            sys.exit(f'STRINGS.{lang}.waDefault nicht in js/site.js gefunden')
        messages[lang] = msg.group(1)
    return phone.group(1), messages


def qr_svg(url, label):
    code = segno.make(url, error='m', micro=False)
    size = code.symbol_size(border=0)[0]
    path = re.search(r' d="([^"]+)"', code.svg_inline(dark=INK, border=0)).group(1)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges" '
            f'role="img" aria-label="{label}"><path stroke="{INK}" d="{path}"/></svg>')


def main():
    phone, messages = read_js()
    for lang, (path, label) in TARGETS.items():
        url = f'https://wa.me/{phone}?text={quote(messages[lang], safe="")}'
        (ROOT / path).write_text(qr_svg(url, label), encoding='utf-8')
        print(f'{path}: {messages[lang]}')


if __name__ == '__main__':
    main()
