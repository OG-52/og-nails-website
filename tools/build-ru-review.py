#!/usr/bin/env python3
"""Erzeugt tools/out/ru-review.html: alle russischen Texte der Seite zum Gegenlesen durch Olga.

    python3 tools/build-ru-review.py

Quelle sind dieselben Tabellen, aus denen tools/build-ru.py die russische Seite baut (TEXT, SHOTS),
plus STRINGS in js/site.js. Gruppiert nach Seitenabschnitt (Position in ru/index.html), doppelte Texte
(z. B. FAQ im JSON-LD) nur einmal, Fotos mit Vorschaubild neben Bildunterschrift und Alt-Text.
Die Seite merkt sich Häkchen im Browser und schickt Korrekturen per WhatsApp zurück.
Benötigt pillow (wie tools/build-logo.py).
"""
import base64
import html
import importlib.util
import io
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'tools' / 'out' / 'ru-review.html'
TEMPLATE = ROOT / 'tools' / 'ru-review.template.html'
THUMB_PX = 240
CYR = re.compile(r'[А-Яа-яЁё]')
ATTR_NAMES = 'content|alt|aria-label|title|data-o|placeholder'
ATTRS = rf'(?:{ATTR_NAMES})'
HEAD_GROUP = 'Для Google и соцсетей (на странице не видно)'
JS_GROUP = 'Сообщения WhatsApp и подсказки (подставляются автоматически)'
PHOTO_GROUP = 'Фото: подпись и описание'
SECTIONS = {
    'header': 'Шапка и меню', 'top': 'Первый экран', 'preise': 'Цены', 'studio': 'Сцена «Пять лет»',
    'ueber-mich': 'Обо мне', 'galerie': 'Галерея', 'ablauf': 'Три шага', 'bewertungen': 'Отзывы',
    'faq': 'Частые вопросы', 'termin': 'Запись', 'kontakt': 'Контакты', 'footer': 'Подвал страницы',
    'pick': 'Панель после выбора цены', 'lb': 'Просмотр фото',
}
# Teile der Seite, die niemand liest: Suchbeschreibung für Claude, reine Sprach-Attribute
SKIP_MARKERS = ('name="claude:search"', '<html lang=')
SKIP_CONTEXT = 40
HINTS = {
    'aria-label': 'Не видно — читает программа для незрячих', 'alt': 'Не видно — читает программа для незрячих',
    'title': 'Всплывающая подсказка', 'data-o': 'Попадает в сообщение WhatsApp', 'placeholder': 'Подсказка в поле',
}


def load_build_ru():
    spec = importlib.util.spec_from_file_location('build_ru', ROOT / 'tools' / 'build-ru.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def plain(fragment):
    t = re.sub(r'<br\s*/?>', ' ', fragment)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'^[^<]*>|<[^>]*$', ' ', t)  # TEXT-Bausteine dürfen mitten in einem Tag beginnen oder enden
    t = html.unescape(t).replace(' ', ' ')
    return re.sub(r'\s+', ' ', t).strip()


def text_parts(fragment):
    """Lesbare Textstücke eines HTML-Fragments als (Text, Attribut): Attributwerte, JSON-LD-Felder, Textknoten."""
    if '"@type"' in fragment or fragment.lstrip().startswith('"description"'):
        return [(html.unescape(v), '') for v in re.findall(r'"(?:name|text|description)":"([^"]*)"', fragment)]
    parts = [(plain(v), attr) for attr, v in re.findall(rf'({ATTR_NAMES})="([^"]*)"', fragment)]
    body = re.sub(rf'(?:{ATTRS}|href|class|id|style|src|hreflang|rel|target|role|width|height|loading|decoding|data-\w+)="[^"]*"', '', fragment)
    return [(t, attr) for t, attr in parts + [(plain(body), '')] if t]


def landmarks(page):
    marks = [(page.index('<body'), SECTIONS['header'])]
    for m in re.finditer(r'<(section|footer|div|dialog)\b[^>]*\bid="([\w-]+)"|<footer class="site"', page):
        key = m.group(2) or 'footer'
        if key in SECTIONS:
            marks.append((m.start(), SECTIONS[key]))
    return sorted(marks)


def section_at(marks, pos):
    if pos < marks[0][0]:
        return HEAD_GROUP
    return [label for start, label in marks if start <= pos][-1]


def locate(page, fragment):
    pos = page.find(fragment)
    if pos < 0:  # build-ru.py setzt lokale Pfade auf ../
        pos = page.find(re.sub(r'(src|href)="(?!https?:|#|mailto:|tel:|\.\./)', r'\1="../', fragment))
    return pos


def skipped(src, de_frag):
    at = src.find(de_frag)
    context = src[max(0, at - SKIP_CONTEXT):at] + de_frag if at >= 0 else de_frag
    return any(marker in context for marker in SKIP_MARKERS)


def text_items(mod, page, marks):
    src = (ROOT / 'index.html').read_text()
    items = []
    last_pos = 0
    for i, entry in enumerate(mod.TEXT):
        de_frag, ru_frag = entry[0], entry[1]
        if skipped(src, de_frag):
            continue
        pos = locate(page, ru_frag)
        last_pos = pos if pos >= 0 else last_pos
        ru_parts = [p for p in text_parts(ru_frag) if CYR.search(p[0])]
        de_parts = [t for t, _ in text_parts(de_frag)]
        for j, (ru, attr) in enumerate(ru_parts):
            de = de_parts[j] if len(de_parts) == len(ru_parts) else ' · '.join(de_parts)
            group = section_at(marks, last_pos)
            label = '' if group == HEAD_GROUP else HINTS.get(attr, '')
            items.append({'id': f'T{i:03d}.{j}', 'group': group, 'pos': last_pos, 'de': de, 'ru': ru, 'label': label})
    return items


def js_items():
    js = (ROOT / 'js' / 'site.js').read_text()

    def strings(block):
        found = re.findall(r"^\s{4}(\w+): (.+?),?$", block, re.M)
        return {k: re.sub(r"^(?:\w+ => )?[`'\[]+|[`'\]]+$", '', v.strip()).replace("', '", ', ') for k, v in found}

    de = strings(js[js.index('  de: {'):js.index('  ru: {')])
    ru = strings(js[js.index('  ru: {'):js.index('const T = ')])
    return [{'id': f'JS.{k}', 'group': JS_GROUP, 'de': de.get(k, ''), 'ru': v} for k, v in ru.items() if CYR.search(v)]


def thumb(num):
    with Image.open(ROOT / 'assets' / 'web' / f'nails-{num}-640.webp') as im:
        small = im.convert('RGB')
        small.thumbnail((THUMB_PX, THUMB_PX))
        buf = io.BytesIO()
        small.save(buf, 'WEBP', quality=62)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


def photo_items(mod):
    src = (ROOT / 'index.html').read_text()
    photos = []
    for num, (alt_ru, cap_ru) in mod.SHOTS.items():
        shot = re.search(rf'<img src="assets/web/nails-{num}-640\.webp(?:\?v=\d+)?"[^>]*alt="([^"]*)"[^>]*><span class="cap">(.*?)</span>', src)
        if not shot:
            raise SystemExit(f'Foto {num} steht in SHOTS, aber nicht in index.html')
        photos.append({'num': num, 'img': thumb(num), 'items': [
            {'id': f'F{num}.cap', 'label': 'Подпись', 'de': plain(shot.group(2)), 'ru': cap_ru},
            {'id': f'F{num}.alt', 'label': 'Описание для незрячих и Google', 'de': html.unescape(shot.group(1)), 'ru': alt_ru},
        ]})
    return photos


def unique(items):
    """Gleicher russischer Text nur einmal; sichtbare Stelle vor <head>-Duplikat (FAQ im JSON-LD)."""
    seen, out = set(), []
    for item in sorted(items, key=lambda x: (x['group'] == HEAD_GROUP, x.get('pos', 0))):
        key = item['ru'].strip().lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def font_faces():
    # eingebettet statt Google Fonts: die Seite verbindet sich mit keinem Schriftanbieter (wie die Website selbst)
    faces = [('Cormorant Garamond', '500', 'cormorant-garamond.woff2'), ('Manrope', '400 800', 'manrope.woff2')]
    return ''.join(
        f"@font-face{{font-family:'{family}';font-weight:{weight};font-display:swap;"
        f"src:url(data:font/woff2;base64,{base64.b64encode((ROOT / 'assets' / 'fonts' / name).read_bytes()).decode()}) format('woff2')}}"
        for family, weight, name in faces)


def main():
    mod = load_build_ru()
    page = (ROOT / 'ru' / 'index.html').read_text()
    marks = landmarks(page)
    texts = unique(text_items(mod, page, marks))
    order = list(dict.fromkeys(item['group'] for item in sorted(texts, key=lambda x: x['pos']) if item['group'] != HEAD_GROUP))
    order.insert(order.index(SECTIONS['preise']) + 1, JS_GROUP)
    groups = [{'name': name, 'items': [{k: v for k, v in it.items() if k in ('id', 'de', 'ru', 'label') and v} for it in texts if it['group'] == name]}
              for name in order if name != JS_GROUP]
    groups.insert(order.index(JS_GROUP), {'name': JS_GROUP, 'items': js_items()})
    groups.append({'name': PHOTO_GROUP, 'photos': photo_items(mod)})
    groups.append({'name': HEAD_GROUP, 'items': [{k: v for k, v in it.items() if k in ('id', 'de', 'ru', 'label') and v} for it in texts if it['group'] == HEAD_GROUP]})

    data = json.dumps(groups, ensure_ascii=False).replace('</', '<\\/')
    OUT.parent.mkdir(exist_ok=True)
    logo = re.search(r'<symbol id="og-wordmark".*?</symbol>', (ROOT / 'index.html').read_text(), re.S).group(0)
    sprite = f'<svg width="0" height="0" style="position:absolute" aria-hidden="true">{logo}</svg>'
    page = TEMPLATE.read_text()
    for marker in ('/*__DATA__*/[]', '<!--__LOGO__-->', '/*__FONTS__*/'):
        if page.count(marker) != 1:
            raise SystemExit(f'Platzhalter {marker} fehlt oder steht mehrfach in {TEMPLATE.name}')
    OUT.write_text(page.replace('/*__DATA__*/[]', data).replace('<!--__LOGO__-->', sprite).replace('/*__FONTS__*/', font_faces()))
    total = sum(len(g.get('items', [])) + 2 * len(g.get('photos', [])) for g in groups)
    print(f'{OUT.relative_to(ROOT)} geschrieben: {total} Texte in {len(groups)} Gruppen, {OUT.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
