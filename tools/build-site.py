#!/usr/bin/env python3
"""Baut dist/ für Cloudflare Pages: die Website ohne Werkzeuge, Tests und Projektnotizen.

Cloudflare Pages (Build-Befehl `python3 tools/build-site.py`, Ausgabeordner `dist`) und tests/serve.mjs
nutzen dasselbe Skript, damit die Tests genau das prüfen, was online geht.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist"

# Alles im Projektordner geht online, außer diesen Einträgen und allem, was mit einem Punkt beginnt (.git, .claude …).
EXCLUDE = {"dist", "tests", "tools", "node_modules", "CLAUDE.md", "README.md", "vercel.json"}
REQUIRED = ("index.html", "ru/index.html", "404.html", "impressum.html", "datenschutz.html",
            "_headers", "_redirects", "robots.txt", "sitemap.xml")
SKIP_INSIDE = shutil.ignore_patterns(".*", "__pycache__")


def build() -> list[Path]:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for entry in sorted(ROOT.iterdir()):
        if entry.name.startswith(".") or entry.name in EXCLUDE:
            continue
        target = OUT / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, ignore=SKIP_INSIDE)
        else:
            shutil.copy2(entry, target)
    return [p for p in OUT.rglob("*") if p.is_file()]


def main() -> None:
    files = build()
    missing = [rel for rel in REQUIRED if not (OUT / rel).is_file()]
    if missing:
        sys.exit(f"dist/ unvollständig, es fehlt: {', '.join(missing)}")
    size_mb = sum(p.stat().st_size for p in files) / 1_000_000
    print(f"dist/ gebaut: {len(files)} Dateien, {size_mb:.1f} MB")


if __name__ == "__main__":
    main()
