# Galerie-Retusche mit Nano Banana Pro

Damit wurden 52 der 53 Galeriefotos in `assets/studio/` nachbearbeitet. Ziel: Sie sollen wie im Studio fotografiert aussehen, ohne die Arbeit zu verfälschen. Licht, Hintergrund und Schärfe dürfen sich ändern. Nägel, Design, Hände und Schmuck bleiben, wie sie sind.

## Einstellungen (Higgsfield)

- Modell `nano_banana_pro`, Auflösung `2k`, Seitenverhältnis `1:1`
- Original (`assets/nails-XX.jpg`) als `image_references` hochladen
- Pro Foto ein Versuch je Runde, Ergebnisse immer gegen das Original prüfen

## Ablauf

1. **Prompt D** (Hintergrund wird zu cremefarbenem Leinen) — Standard.
2. Hat D das Foto zweimal neu komponiert (Hände verschoben, Bildausschnitt anders): **Prompt A**. Er ändert nur das Licht, Requisiten und Ausschnitt bleiben.
3. Nach drei Fehlschlägen bleibt das Original. Das betrifft derzeit **Foto 13**.

Jedes Ergebnis prüfen:

```bash
python3 tools/fidelity.py assets/nails-XX.jpg retusche.png vergleich.jpg
```

Verwerfen, wenn auf dem Vergleichsbogen Rot auf einem Nagel liegt oder wenn die Sättigung deutlich unter ×0,9 fällt (die Nägel werden blasser). Außerdem mit eigenen Augen nachzählen: Steinchen, Glitzer, Linien und Muster müssen alle noch da sein.

Übernehmen (Zuschnitt auf das Seitenverhältnis des Originals, JPEG nach `assets/studio/`, WebP 640/1080 nach `assets/web/`):

```bash
python3 tools/studio.py assets/nails-XX.jpg retusche.png [--box x0 y0 x1 y1]
```

`--box` schneidet in Pixeln des Originals zu, z. B. bei Foto 08 (Balken und Schriftzug aus dem Original entfernt). Das Skript zählt in `index.html` die `?v=`-Nummer des Fotos hoch (Browser-Cache) und warnt, wenn die Retusche schmaler als 1080 px ist. Danach Höhe/Breite des `<img>` in `index.html` prüfen und `python3 tools/build-ru.py` laufen lassen.

## Prompt D — Studio-Hintergrund

```
Retouch this real phone photo of a client's finished manicure into a professional beauty-studio photograph of the very same scene. This is a retouch of this exact photo, not a new photo: every hand, finger and nail must stay at exactly the same position, angle, size and outline as in the source. Do not re-pose, re-arrange, re-frame or re-draw anything.

Change only the surroundings and the light: replace the table, bag, fabric and room under and behind the hands with a clean, seamless backdrop of warm cream linen; soft, even, diffused daylight; gentle natural contact shadows; shallow depth of field; neutral white balance; crisp focus on the nails; no noise. Keep clothing sleeves where they are, only calmer and slightly out of focus.

Keep the natural skin tone of the source (not tanned, not orange) with real skin texture. Keep every nail exactly as it is: same shape, length, color, saturation and brightness (never paler or pastel), same finish (gloss, chrome, cat-eye, glitter), and every glitter particle, rhinestone, stud, dot, line, letter and painted pattern in the same place. Keep rings and jewellery. No props, lamps, reflectors, flowers or bright shapes. No text, no watermark.
```

## Prompt A — nur Licht

```
Professional photo retouch of this real photograph of a client's finished manicure from a nail studio. Output the SAME photograph, re-rendered as if it had been shot by a professional beauty photographer with a full-frame camera and a 100mm macro lens in soft, diffused studio daylight.

Improve ONLY the photographic quality: neutral white balance, natural true-to-life skin tones that keep real skin texture, even exposure with gentle highlights, crisp micro-sharp focus on the nails, no noise, no compression artifacts, and a clean, softly out-of-focus background in the same colors as the original.

The nails must stay EXACTLY as in the source photo: identical nail shape, length and number, identical color and shade, identical finish (gloss, matte, chrome, cat-eye), and every glitter particle, rhinestone, pearl, foil flake, dot, line and painted pattern in the same place. Keep the identical hands, finger pose, rings, jewellery, props, framing and crop. Do not add, remove, redraw, recolor, straighten or perfect any nail or any design detail. No text, no watermark, no logo.
```
