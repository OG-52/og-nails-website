# OG Nails — Website

Offizielle Website für **OG Nails** — Nagelstudio von Olga Görzen in Simbach am Inn.

**Live:** https://ognails-simbach.pages.dev (Cloudflare Pages; eigene Domain noch nicht verbunden — Wunsch: `ognails.de`, Stand 16.12.2026 frei)

## Lokal starten

```bash
# Python
python3 -m http.server 8000

# Node (npx)
npx serve .
```

Dann http://localhost:8000 öffnen. Ein lokaler Server ist nötig, damit Video und Schriften laden.

## Online stellen (Cloudflare Pages)

Jeder Push auf `master` geht automatisch online. Cloudflare baut dabei mit `python3 tools/build-site.py` den Ordner `dist/`: die Website ohne `tests/`, `tools/` und Projektnotizen. Weiterleitungen stehen in `_redirects`, Cache-Regeln in `_headers`.

Einrichtung (einmalig):

1. [dash.cloudflare.com](https://dash.cloudflare.com) → Workers & Pages → Pages → „Mit Git verbinden“ → Repository `og-nails-website`.
2. Produktions-Branch `master`, Framework „Keines“, Build-Befehl `python3 tools/build-site.py`, Ausgabeverzeichnis `dist`.
3. Speichern und bereitstellen. Die Seite ist dann unter `https://<projektname>.pages.dev` erreichbar.

Lokal genau so prüfen wie online: `cd tests && npm test` (der Testserver baut `dist/` und verhält sich wie Cloudflare Pages).

### Domain verbinden

1. Domain bestellen (z. B. STRATO oder direkt bei Cloudflare).
2. Cloudflare → Pages-Projekt → Benutzerdefinierte Domains: `ognails.de` und `www.ognails.de` hinzufügen. Für die Hauptdomain ohne `www` verlangt Cloudflare, dass die Domain als Zone bei Cloudflare liegt (Nameserver beim Anbieter auf Cloudflare umstellen oder die Domain bei Cloudflare registrieren); für `www` genügt ein CNAME auf `<projektname>.pages.dev`. Vorhandene MX-Einträge (E-Mail) beim Umzug der Nameserver mit übernehmen.
3. Sobald Cloudflare die Domain als aktiv anzeigt: `python3 tools/set-domain.py https://ognails.de` — stellt canonical, hreflang, Link-Vorschau-Bild, JSON-LD, Sitemap und robots.txt um und baut die russische Seite neu. Dann committen und pushen.

## Inhalte anpassen

Alle Inhalte befinden sich in `index.html` (Details zu Selektoren in `CLAUDE.md`). Die russische Seite `ru/index.html` wird daraus erzeugt — **nach jeder Änderung an `index.html`**:

```bash
python3 tools/build-ru.py
```

Das Skript bricht ab und nennt die Stelle, wenn ein deutscher Text keine russische Entsprechung mehr hat (z. B. nach einer Preisänderung) — dann in `tools/build-ru.py` den Eintrag anpassen. `ru/index.html` nie von Hand bearbeiten.

- **Preise:** `#menu` (Preis-Buttons) — FAQ-Antwort und JSON-LD im `<head>` mitpflegen
- **Öffnungszeiten:** `#hours` und die Konstanten in `js/site.js`
- **Kontaktdaten:** `.info-list` und Footer; WhatsApp-Nummer als `PHONE` in `js/site.js`
- **Bewertungen:** `.quote` — nur echte Zitate
- **Galerie:** `.shot`-Buttons im `#track`, Kategorie über `data-c`, `data-top` = erscheint unter „Highlights“; russische Bildtexte in `SHOTS` in `tools/build-ru.py`
- **Texte aus JavaScript** (Öffnungsstatus, WhatsApp-Nachrichten): `STRINGS` in `js/site.js`, Deutsch und Russisch
- **WhatsApp-Nummer oder Startnachricht geändert:** danach `python3 tools/build-qr.py`, damit die QR-Codes (Desktop) dieselbe Nachricht öffnen
- **Logo:** nur in `tools/build-logo.py` ändern, dann `python3 tools/build-logo.py` und `python3 tools/build-ru.py` (braucht `pip install fonttools brotli skia-pathops pillow numpy`). Fertige Dateien für Druck und Social Media liegen in `assets/logo/` — `og-nails-profilbild.png` ist das Profilbild für Instagram, Facebook und WhatsApp Business

Farben und Schriften werden in `css/site.css` über CSS Custom Properties (`:root`) gesteuert, Verhalten in `js/site.js`.

## Tests

```bash
cd tests && npm install && npx playwright install chromium webkit
npm test              # Layout, Buchung, Galerie, Menü/Sprache, Performance, Bewegung auf 7 Geräten
npm run lighthouse    # Berichte in tests/reports/
```

## Russische Texte gegenlesen

```bash
python3 tools/build-ru-review.py
```

erzeugt `tools/out/ru-review.html`: alle russischen Texte mit deutschem Original zum Abhaken, Korrekturen gehen per WhatsApp zurück. Am einfachsten als Link teilen; die Datei funktioniert auch direkt im Browser.

## Technik

- HTML5 + CSS3 + Vanilla JavaScript, keine Frameworks, keine Build-Tools
- Mobile-first, getestet von 320 px (iPhone SE 1) bis 1440 px
- Leicht für schwache Handys: kein Video bei Datensparmodus, 2G/3G oder wenig Gerätespeicher; Text sofort sichtbar (LCP < 1 s auf gedrosseltem Moto G4)
- Zweisprachig: Deutsch (`/`) und Russisch (`/ru/`), Umschalter im Header, Wahl wird lokal gemerkt; bei russischer Browsersprache ein dezenter Hinweis
- Terminanfragen ausschließlich per WhatsApp (vorformulierte Nachricht aus der Preisliste, QR-Code für Desktop)
- Schriften selbst gehostet (Cormorant Garamond + Manrope) — keine Verbindung zu Google
- OpenStreetMap-Karte lädt erst nach Klick
- Hero-Video als nahtloser Loop (Breit- und Hochformat), Poster als Fallback
- Scroll-Animationen (Parallaxe, Bild-Zoom, Wort-Highlight, gepinnte Galerie mit Filter) mit `prefers-reduced-motion`-Fallback
- Bilder als WebP in zwei Größen (`assets/web/`), Stimmungsbilder in `assets/ai/`
- Kundenfotos aus Facebook/Instagram: Zuschnitt/Tonwert mit `tools/retouch.py`, dann Studio-Fassung mit Nano Banana 3 (Licht, Hintergrund und Ärmel, die Nägel bleiben unverändert; jede Retusche per `tools/fidelity.py` gegen das Original geprüft — Ablauf in `tools/studio-prompts.md`). Unter der Galerie steht offen, dass die Fotos nachbearbeitet sind
- Getestet mit Playwright auf 7 Geräten (iPhone SE 1 bis Desktop, gedrosseltes Einsteiger-Android) und Lighthouse (lokal gemessen: alle Kategorien 100 auf DE- und RU-Startseite) — siehe „Tests“
