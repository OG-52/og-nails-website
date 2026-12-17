#!/usr/bin/env python3
"""Stellt die Adresse der Website um: canonical, hreflang, og:url/og:image, JSON-LD, Sitemap, robots.txt.

    python3 tools/set-domain.py https://ognails.de

Die bisherige Adresse wird aus dem canonical-Link in index.html gelesen und überall ersetzt;
danach wird ru/index.html neu gebaut. Erst ausführen, wenn die Domain in Cloudflare Pages verbunden ist —
sonst zeigen Link-Vorschauen (WhatsApp, Facebook) und Google auf eine Adresse, die nicht antwortet.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ('index.html', 'sitemap.xml', 'robots.txt', 'tools/build-ru.py')
URL = re.compile(r'https://[a-z0-9-]+(\.[a-z0-9-]+)+')


def current_base():
    index = (ROOT / 'index.html').read_text(encoding='utf-8')
    found = re.search(r'<link rel="canonical" href="(https://[^"/]+)/">', index)
    if not found:
        sys.exit('canonical-Link in index.html nicht gefunden')
    return found.group(1)


def main():
    new = sys.argv[1].rstrip('/') if len(sys.argv) == 2 else ''
    if not URL.fullmatch(new):
        sys.exit('Aufruf: python3 tools/set-domain.py https://neue-domain.de')
    old = current_base()
    if old == new:
        print(f'Adresse ist bereits {new}')
        return
    texts = {rel: (ROOT / rel).read_text(encoding='utf-8') for rel in FILES}
    missing = [rel for rel, text in texts.items() if old not in text]
    if missing:
        sys.exit(f'{old} fehlt in {", ".join(missing)} — nichts geändert')
    for rel, text in texts.items():
        (ROOT / rel).write_text(text.replace(old, new), encoding='utf-8')
        print(f'{rel}: {text.count(old)}× ersetzt')
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'build-ru.py')], check=True)
    print(f'{old} → {new}')


if __name__ == '__main__':
    main()
