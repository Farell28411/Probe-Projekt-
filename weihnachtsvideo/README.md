# Winterglanz – Weihnachts-Tanzgala (Animationsfilm in zwei Teilen und ein Quiz)

- Teil 1: `winterglanz_klein.mp4` – 2:22 Minuten, Kamerafahrt bis zur Quizfrage
- Teil 2: `winterglanz2_klein.mp4` – 1:10 Minuten, Nicola aus Weimar meldet sich; endet auf der Quiz-Tafel
- Teil 3: `das_grosse_quiz.html` – das Quiz zum Antippen; eine einzige Datei, läuft ohne Internet im Browser (Computer, Android).
  Für iPhone und iPad: `das_grosse_quiz.epub`, dasselbe Spiel als interaktives Buch für die App „Bücher“

Beide Filme 1280 × 720, 25 Bilder/s, mit Ton. Die Full-HD-Fassungen liegen wegen ihrer Größe nicht im Repository; sie
lassen sich mit den Schritten unten neu erzeugen.

Eigenständiger 3D-Trickfilm: eigene Show, eigenes Bühnenbild, eigene Musik. Die auftretenden Personen sind
stilisierte Trickfiguren; die Stimmen sind neutrale Computerstimmen, **keine** Nachahmung der echten Personen,
und der Text ist frei erfunden.

## Ablauf Teil 1

| Zeit | Szene |
|---|---|
| 0:00 – 0:16 | Kamerafahrt durch das volle Studio |
| 0:16 – 0:48 | Gruppentanz mit sechs Paaren |
| 0:48 – 1:12 | Begrüßung durch Daniel Hartwich und Victoria Swarovski, Ankündigung der Jury |
| 1:12 – 1:58 | Einzug: Jorge González, Motsi Mabuse, Joachim Llambi |
| 1:58 – 2:08 | Frage nach Freiwilligen für das Quiz |
| 2:08 – 2:22 | Schwenk über das Publikum, Ende |

## Ablauf Teil 2

| Zeit | Szene |
|---|---|
| 0:00 – 0:05 | Nicola meldet sich im Publikum |
| 0:05 – 0:25 | Die Moderatoren holen sie am Platz ab und begleiten sie zur Tanzfläche |
| 0:25 – 0:43 | Nicola stellt sich vor |
| 0:43 – 0:57 | Daniel: „Das darfst du jetzt unter Beweis stellen“, strenger Blick von Joachim Llambi |
| 0:57 – 1:10 | Der große Bildschirm fährt herunter, Quiz-Tafel füllt das Bild |

## Teil 3: Das Quiz

- 20 zufällige Fragen aus 170 (`quiz/fragen.json`); bereits gestellte Fragen kommen erst wieder dran, wenn alle durch sind
- Nach dem Antippen sagt ein Jurymitglied, ob es richtig oder falsch war; danach heben alle drei ihre Tafeln (je 10 oder 0 Punkte)
- Höchstens 600 Punkte. Die Krone gibt es für **mehr** als 80 Prozent, also ab 17 richtigen Antworten (510 Punkte)
- Zwischenstand nach Frage 10, am Ende Krönung zum „König von Köln-Ostendorf“ oder ein tröstlicher Abschied
- Die richtigen Antworten und Erklärungen stammen aus der gelieferten Fragenliste und wurden nicht einzeln nachgeprüft;
  die falschen Antwortmöglichkeiten (`quiz/falsch.txt`) sind dazuerfunden

## Aufbau

- `src/quizfilm.js` – kurze Szenen für das Quiz · `src/regalia.js` – Krone, Mantel, Punktetafeln
- `quiz/vorlage.html`, `quiz/logik.js` – Oberfläche und Spielablauf · `quiz/texte.py` – alle Sprüche
- `quiz/klang.py` – Musik und Stimmen als MP3 · `quiz/clips.py` – Szenen als kleine Videos · `quiz/bauen.py` – setzt alles zu einer Datei zusammen · `quiz/buch.py` – Fassung als EPUB
- `src/film.js` – Drehbuch, Kamera, Licht, Einblendungen · `src/dance.js` – Choreografie und Schritte
- `src/film2.js` – Drehbuch für Teil 2 (nutzt `film.js`) · `src/screen.js` – Bildschirm und Quiz-Tafel
- `src/figure.js`, `src/cast.js` – Figuren · `src/set.js` – Studio · `src/crowd.js` – Publikum
- `audio/script.json`, `audio/script2.json` – Sprechtexte · `audio/tts.py` – Sprachausgabe · `audio/timeline.py` – Einsatzzeiten und Lippenbewegung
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

Für Teil 2: `tts.py <modellordner> stimmen2 0/1 script2.json`, `timeline.py stimmen2 script2.json timeline2.json`,
`music.py stimmen2 arbeit ton2.wav 2` und `src/film2.js` statt `src/film.js`.

Für das Quiz: `quiz/texte.py`, `tts.py <modellordner> stimmen3 0/1 script_quiz.json`, `timeline.py stimmen3 script_quiz.json timeline_quiz.json`,
`src/quizfilm.js` bündeln und mit 1280 × 720 rendern, `window.CLIPS` als `clips.json` speichern, dann `quiz/clips.py`, `quiz/klang.py` und
`quiz/bauen.py` oder `quiz/buch.py` (Aufrufe stehen jeweils oben in der Datei).

## Fremdbestandteile

Stimmen: Piper „Thorsten“, „Thorsten emotional“ und „Kerstin“ (CC0), „Eva“, „Ramona“, „Karlsson“ (Datensätze M-AILABS, freie Nutzung auch kommerziell; © 2017–2019 the original creators @ M-AILABS, © 2020 I. Celeste Aurora Solak) · Klänge: FluidR3 GM (MIT) · 3D: three.js (MIT) · Schriften: Great Vibes, Montserrat (OFL)
