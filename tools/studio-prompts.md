# Galerie-Retusche mit Nano Banana 3

Damit sind alle 53 Galeriefotos in `assets/studio/` nachbearbeitet. Ziel: Sie sollen wie im Studio fotografiert aussehen, ohne die Arbeit zu verfälschen.

- **Darf sich ändern:** Licht, Hintergrund, Ärmel und Schärfe.
- **Bleibt unverändert:** Nägel, Design, Hände, Tattoos und Schmuck.

Die erste Runde lief mit Nano Banana Pro und war zu zaghaft: Holztische, karierte Blusen und grüne Pullover blieben, und Foto 13 scheiterte dreimal. Nano Banana 3 mit Prompt F räumt die Umgebung konsequent auf und lässt die Nägel stehen.

## Einstellungen (Higgsfield)

- Modell `nano_banana_3`, Auflösung `2k`, `thinking_level: high`, `use_case: product`.
- Seitenverhältnis am Original ausrichten:
  - 1:1 ist Standard.
  - Foto 26 (1080 × 791): 4:3.
  - Foto 08: 4:5. Vorher nur den Bildbereich ohne schwarze Balken hochladen, Box `8 244 632 944`.
- Original als `image_references` einbinden. Entweder `media_upload` mit anschließendem PUT und `media_confirm`, oder `media_import_url` auf die Live-Adresse `…/assets/nails-XX.jpg`.
- Viele Fotos auf einmal:
  - `generate_image_batch` nimmt höchstens 12 Aufträge pro Aufruf.
  - Prompts nicht 53-mal abtippen. Ein kleines Skript in der Higgsfield-Sandbox schreibt `batchN.json`; der Aufruf verweist mit `{"ref": "sandbox:~/nb3/batchN.json#/requests"}` darauf.
  - Ergebnisse mit `jobs_wait` abholen (höchstens 12 Jobs pro Aufruf).
- Kosten: 0,75 Credits pro Bild (Stand Dezember 2026).

## Prompt F — Standard

`{UMGEBUNG}` ist normalerweise der Standardsatz. Bei Requisiten, die zur Inszenierung gehören, kommt der Satz aus der Tabelle darunter.

```
Professional beauty-studio photograph of this exact client manicure, as if re-shot by a nail-salon photographer for a premium portfolio. Edit THIS photo: keep the exact composition, framing, hand pose, finger positions and every nail exactly where they are.

{UMGEBUNG} Clothing sleeves become a plain soft cream knit, calm and slightly out of focus. Remove logos, watermarks and text.

Light: large soft window light from the upper left, gentle fill, soft natural contact shadows under the hands, no harsh highlights, neutral-warm white balance, crisp macro sharpness on the nails, subtle shallow depth of field. High-end but natural.

Skin: natural, even tone with real texture. Keep tattoos, freckles and veins. Do not change the cuticles or the skin around the nails.

Nails: absolutely unchanged. Same number, shape, length, colour, saturation and brightness (never paler), same finish (gloss, chrome, cat-eye, glitter) and every decoration (rhinestones, studs, foil, dots, lines, letters, painted patterns) in the same place. Keep rings and jewellery. No new props, no text, no watermark.
```

Standard für `{UMGEBUNG}`:

```
Replace the table, wood, fabric, room and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit.
```

Fotos mit Requisiten (Rest des Prompts wie oben):

| Foto | `{UMGEBUNG}` |
|---|---|
| 07 | Replace the dark table, room and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. Keep the pink flower exactly as it is, it is part of the styling. |
| 08 | Replace the dark background, black bars and clothing with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. Keep the chunky gold chain held in the hand exactly as it is, it is part of the styling. Remove the 'OG Nails' lettering. |
| 12 | Replace the table, wood, room and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. Keep the iridescent holographic pouch under the hand exactly as it is, it is part of the styling. |
| 14 | Replace the table, crumpled white tissue, room and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. |
| 24 | Replace the grey paving stones and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. Keep the fluffy cream sherpa fabric the hand rests on exactly as it is, it is part of the styling. |
| 27 | Replace the table, room and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. Keep the white flowers exactly as they are, they are part of the styling. |
| 29 | Replace the table, room and any clutter with one seamless, clean backdrop of warm ivory-cream (soft matte paper or fine linen), evenly lit. Keep the gold crystal bangle the hands hold exactly as it is, it is part of the styling. |

## Prüfen

```bash
python3 tools/fidelity.py assets/nails-XX.jpg retusche.png vergleich.jpg
```

- **Messwerte der Runde:** Hand-SSIM meist 0,8–0,95, Sättigung ×0,95–1,03.
- **Verwerfen**, wenn Rot auf einem Nagel liegt oder die Sättigung deutlich unter ×0,9 fällt (die Nägel werden blasser).
- **Ausnahme Ausschnitt:** Verschiebt das Modell den Bildausschnitt leicht, ist die Karte überall rot und der SSIM niedrig. Das war bei 08 (0,46) und 13 (0,59) so. Dann entscheidet der Vergleich Nagel für Nagel in voller Größe.
- **Immer mit eigenen Augen vergrößert nachzählen:** Steinchen, Glitzer, Linien, Schriftzüge („GIRL BOSS“, „Beauty“) und Muster müssen alle noch da sein.

## Übernehmen

```bash
python3 tools/studio.py assets/nails-XX.jpg retusche.png
python3 tools/studio.py assets/nails-08.jpg retusche-08.png --box 8 244 632 944 --box-only
```

Das Skript erledigt Folgendes:

- schneidet auf das Seitenverhältnis des Originals zu;
- schreibt das JPEG nach `assets/studio/`;
- schreibt die WebPs (640 und 1080) nach `assets/web/`;
- zählt in `index.html` die `?v=`-Nummer des Fotos hoch (Browser-Cache);
- warnt, wenn die Retusche schmaler als 1080 px ist.

Optionen:

- `--box` schneidet in Pixeln des Originals zu.
- `--box-only` sagt dem Skript, dass schon der Ausschnitt statt des ganzen Originals retuschiert wurde.

Danach Breite und Höhe der `<img>` in `index.html` prüfen und `python3 tools/build-ru.py` laufen lassen.

Kommt die Retusche mit Ärmeln oder Umgebung zurück, die sich deutlich geändert haben, muss der Hinweis `.gal-note` unter der Galerie das ehrlich nennen. Derzeit steht dort: „Licht, Hintergrund, Ärmel“.
