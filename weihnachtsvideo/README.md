# Winterglanz – Weihnachts-Tanzgala (Animationsfilm)

`winterglanz_klein.mp4` – 2:22 Minuten, 1280 × 720, 25 Bilder/s, mit Ton. Die Full-HD-Fassung (94 MB) liegt wegen
ihrer Größe nicht im Repository; sie lässt sich mit den Schritten unten neu erzeugen.

Eigenständiger 3D-Trickfilm: eigene Show, eigenes Bühnenbild, eigene Musik. Die auftretenden Personen sind
stilisierte Trickfiguren; die Stimmen sind neutrale Computerstimmen, **keine** Nachahmung der echten Personen,
und der Text ist frei erfunden.

## Ablauf

| Zeit | Szene |
|---|---|
| 0:00 – 0:16 | Kamerafahrt durch das volle Studio |
| 0:16 – 0:48 | Gruppentanz mit sechs Paaren |
| 0:48 – 1:12 | Begrüßung durch Daniel Hartwich und Victoria Swarovski, Ankündigung der Jury |
| 1:12 – 1:58 | Einzug: Jorge González, Motsi Mabuse, Joachim Llambi |
| 1:58 – 2:08 | Frage nach Freiwilligen für das Quiz |
| 2:08 – 2:22 | Schwenk über das Publikum, Ende |

## Aufbau

- `src/film.js` – Drehbuch, Kamera, Licht, Einblendungen · `src/dance.js` – Choreografie und Schritte
- `src/figure.js`, `src/cast.js` – Figuren · `src/set.js` – Studio · `src/crowd.js` – Publikum
- `audio/script.json` – Sprechtexte · `audio/tts.py` – Sprachausgabe · `audio/timeline.py` – Einsatzzeiten und Lippenbewegung
- `audio/music.py` – Komposition, Applaus, Mischung · `render.cjs` – Einzelbilder

## Neu erzeugen

Benötigt: Node mit `three`, `esbuild`, `playwright`, `@fontsource/great-vibes`, `@fontsource/montserrat`; Python mit
`piper-tts`, `sherpa-onnx`, `numpy`, `scipy`, `soundfile`, `mido`; außerdem `ffmpeg`, `fluidsynth`, `fluid-soundfont-gm`.

```bash
python audio/tts.py <modellordner> stimmen          # nur nötig, wenn sich Texte ändern
python audio/timeline.py stimmen                    # schreibt src/timeline.json
python audio/music.py stimmen arbeit ton.wav
esbuild src/film.js --bundle --loader:.woff2=dataurl --outfile=film.bundle.js
node render.cjs film.bundle.js bilder 1920 1080 25 0 1
ffmpeg -framerate 25 -i bilder/%05d.jpg -i ton.wav -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k winterglanz.mp4
```

## Fremdbestandteile

Stimmen: Piper „Thorsten“ und „Kerstin“ (CC0) · Klänge: FluidR3 GM (MIT) · 3D: three.js (MIT) · Schriften: Great Vibes, Montserrat (OFL)
