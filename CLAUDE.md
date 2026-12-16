## Lokaler Dev & Deploy

```bash
# Lokal
python3 -m http.server 8000   # oder: npx serve .
# Kein Build-Schritt. Direkt im Browser öffnen reicht (Video/Fonts brauchen aber einen Server).

# Deploy
git push   # → Vercel auto-deploy (kein Build-Command konfiguriert)
```

## Stack

- **Kein Framework, kein Build-Tool** — HTML5 + CSS3 + Vanilla JS
- **Vercel** (static hosting). `vercel.json`: Redirect `/danke.html` → `/`, Cache-Header für `assets/fonts|web|ai|video`
- Schriften **selbst gehostet** (DSGVO, keine Google-Verbindung): Cormorant Garamond (Headlines, Preise) + Manrope (Text) in `assets/fonts/`
- **Mobile-first**: Der Großteil der Besucher kommt per Handy — jede Änderung zuerst bei 375–390px prüfen

## Architektur

Markup in `index.html`, Styles in `css/site.css` (Tokens in `:root`), Logik in `js/site.js`.

**Zweisprachig (DE/RU).** `ru/index.html` ist **generiert** — nie von Hand bearbeiten. Nach jeder Änderung an `index.html`: `python3 tools/build-ru.py`. Das Skript ersetzt jeden deutschen Baustein aus seiner Tabelle `TEXT` (mit erwarteter Anzahl), übersetzt Bild-Alt-Texte und Bildunterschriften per Fotonummer (`SHOTS`), setzt lokale Pfade auf `../` und bricht ab, wenn ein Baustein nicht mehr passt oder irgendwo noch lateinischer Text steht, der nicht in `LATIN_OK` (Marken, Adresse, Namen) erlaubt ist. Neues Galerie-Foto ⇒ Eintrag in `SHOTS` ergänzen. Texte, die JavaScript setzt (Status, WhatsApp-Nachrichten, „№“), stehen in `STRINGS` in `js/site.js`; die Sprache kommt aus `<html lang>`. Bewertungen bleiben im deutschen Original (`blockquote lang="de"`). Russisch in der „вы“-Form. Russische Texte wurden mit LanguageTool, der macOS-Rechtschreibprüfung, pymorphy3 und Rückübersetzung geprüft; Fachwörter wie „нюд“, „гелевый“, „омбре“ sind bewusst so und keine Fehler. „Записаться“ = Termin buchen, „окошко“ = freier Termin. Rechtliches in `datenschutz.html` / `impressum.html` (eigenes Inline-CSS, gleiche Fonts). Logo = Wortmarke „OG“ mit goldenem Glanzpunkt über „— NAILS —“ (Cormorant Garamond + Manrope, als Pfade). Alles kommt aus `tools/build-logo.py`: SVG-Symbole `#og-wordmark` (Header, Footer) und `#og-mono` (Preisliste, Über mich) inline in `index.html`, `impressum.html`, `datenschutz.html`, `assets/favicon.svg`, `assets/apple-touch-icon.png` und `assets/logo/` (SVG/PNG für hell und dunkel, Profilbild 1080 px für Instagram/Facebook/WhatsApp). Logo nie in den HTML-Dateien von Hand ändern, sondern im Skript; danach `tools/build-ru.py`. Benötigt `pip install fonttools brotli skia-pathops pillow numpy`.

Bilder:
- `assets/nails-XX.jpg` — Originalfotos (01–14 alt, 15–28 vom Instagram-Account, 29–54 vom Facebook-Profil, aufbereitet mit `tools/retouch.py`: Zuschnitt, Tonwert, Schärfe, kein KI-Schritt), ausgeliefert als `assets/web/nails-XX-{640,1080}.webp`. Galerie lädt 640, die Lightbox tauscht automatisch auf 1080.
- `assets/ai/` — KI-generierte Stimmungsbilder (Higgsfield, Nano Banana Pro): Seide (Preise), Maniküre-Tisch mit Goldwerkzeug (Szene „Fünf Jahre“, `studio-table-*`, Hochformat für ≤900px), Espresso/Blattgold (Bewertungen), Nagellack-Stillleben (Termin). Keine Nägel/Kundinnen — die Arbeiten sind ausschließlich echte Fotos.
- `assets/video/hero-{wide,portrait}.mp4` — Hero-Loop (Higgsfield Happy Wan, nahtlos per 1-s-Crossfade), Poster `assets/ai/hero-poster-*.webp` = erstes Video-Frame. Portrait-Version für ≤900px.
- `assets/qr-whatsapp.svg` / `qr-whatsapp-ru.svg` — QR-Code auf den WhatsApp-Chat mit deutscher bzw. russischer Startnachricht (nur Desktop sichtbar). Erzeugt von `tools/build-qr.py` aus `PHONE` und `STRINGS.*.waDefault` in `js/site.js` — nach Änderung der Nummer oder Startnachricht neu laufen lassen (`pip install segno`).
- **Adresse der Seite** (canonical, hreflang, og:url/og:image, JSON-LD, Sitemap, robots.txt) nie von Hand ändern: `python3 tools/set-domain.py https://neue-domain.de`. Derzeit `https://ognails-simbach.vercel.app`; erst umstellen, wenn die neue Domain in Vercel verbunden ist.
- `images/gallery/` sind Duplikate, nur behalten, weil alte Social-Vorschauen darauf verlinken.

Neues Galerie-Foto: aufbereiten mit `python3 tools/retouch.py original.jpg assets/nails-55.jpg [fx fy]` (fx/fy = Ausschnitt 0–1), dann
```bash
cwebp -q 78 -m 6 -resize 640 0 assets/nails-29.jpg -o assets/web/nails-29-640.webp
cwebp -q 78 -m 6 -resize 1080 0 assets/nails-29.jpg -o assets/web/nails-29-1080.webp
```
und einen `.shot`-Button im `#track` ergänzen — `data-c` ist die Filterkategorie (`nude`, `farbe`, `glitzer`, `design`), `data-top` nimmt es in die „Highlights“ auf (Standardfilter, ~20 Stück). Russische Texte in `SHOTS` (`tools/build-ru.py`) ergänzen, dann das Skript laufen lassen.

## Wichtige Stellen in index.html

| Inhalt | Selektor / Suche |
|---|---|
| Preise | `#menu` — jeder Preis ist ein `button.pr`; `data-o` ist der Text, der in die WhatsApp-Nachricht übernommen wird. FAQ-Antwort „Was kostet ein Termin?“ + FAQPage-JSON-LD im `<head>` mitpflegen |
| Öffnungszeiten | `#hours` (+ Konstanten `OPEN_MIN`/`CLOSE_MIN` in `js/site.js`, JSON-LD, FAQ) |
| Kontaktdaten | `.info-list`, Footer, JSON-LD; WhatsApp-Nummer zentral als `PHONE` in `js/site.js` (alle `.js-wa`-Links werden daraus gebaut), außerdem in beiden QR-Codes |
| Bewertungen | `.quote` — nur echte Zitate verwenden |
| FAQ | `#faq` (`details name="faq"`) + identischer Text im FAQPage-JSON-LD |
| Karte | `#map[data-src]` — OSM-Embed, Marker 48.25976 / 13.00645 (per Nominatim geprüft) |

## Nicht-offensichtliche Eigenheiten

**Buchung nur per WhatsApp.** Es gibt bewusst kein Formular (die Inhaberin schaut keine Formular-Mails an). Preis antippen → `#pick`-Leiste unten mit vorformulierter WhatsApp-Nachricht.

**Karte lädt erst nach Klick** („Karte laden“) — vorher keine Verbindung zu OpenStreetMap. So steht es auch in der Datenschutzerklärung; nicht auf automatisches Laden umstellen, ohne die Erklärung anzupassen.

**Hero-Video** wird erst nach `load` gesetzt (nicht bei `prefers-reduced-motion` oder Datensparmodus), pausiert außerhalb des Viewports. Kann der Browser nicht autoplayen, bleibt das Poster stehen.

**Scroll-Szenen** (`js/site.js`, ein rAF-Loop): `[data-speed]` = Parallaxe relativ zum Elternelement (auf Mobil gedämpft), `#studio` = sticky Bild-Zoom per `clip-path`, `#statement` = Wörter leuchten beim Scrollen auf, `#galerie` = ab 900px Breite gepinnte Horizontal-Galerie in zwei Reihen (Höhe per JS, wird nach Filterwechsel neu berechnet), darunter native Swipe-Leiste. Alles ist unter `prefers-reduced-motion` abgeschaltet.

**Sprachwahl:** Umschalter `.lang` im Header. Ein Klick merkt die Wahl in `localStorage` (`og-lang`) und hängt die aktuelle Sektion als Hash an. Der Hinweis `#langHint` (nur auf der DE-Seite) erscheint nur, wenn noch nichts gemerkt ist und die erste Browsersprache Russisch ist — so steht es auch in der Datenschutzerklärung (§ 25 Abs. 2 Nr. 2 TDDDG). Vercel leitet `/ru` auf `/ru/` um, sonst zeigen die relativen Links der RU-Seite falsch.

**Touch:** Galerie-Bildunterschriften sind auf Touch-Geräten (`hover:none`) immer sichtbar; die Lightbox lässt sich wischen (links/rechts blättern, nach unten schließen).
