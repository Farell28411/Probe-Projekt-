# Let’s Dance: Weihnachtsgala mit Quiz (inoffizieller Fan-Trickfilm)

**Alles in einem:** Film 1 → Knopf „Ich will mitmachen“ → Film 2 → ohne Schnitt weiter ins Quiz

- `lets_dance_gala.epub` – für iPhone und iPad, öffnet sich in der App „Bücher“
- `lets_dance_gala.html` – für Computer und Android; eine einzige Datei, läuft ohne Internet im Browser (Filme etwas kleiner)

Die beiden Filme einzeln (1280 × 720, 25 Bilder/s, mit Ton): `lets_dance_film1.mp4` (2:22 Minuten) und `lets_dance_film2.mp4` (1:10 Minuten).

Privates Fan-Projekt, nicht von RTL oder der Sendung „Let’s Dance“ und nicht mit ihnen abgestimmt: eigenes Bühnenbild,
eigene Musik, kein Original-Logo. Die auftretenden Personen sind stilisierte Trickfiguren; die Stimmen sind neutrale
Computerstimmen, **keine** Nachahmung der echten Personen, und der Text ist frei erfunden.

## Ablauf Teil 1

| Zeit | Szene |
|---|---|
| 0:00 – 0:16 | Kamerafahrt durch das volle Studio |
| 0:16 – 0:48 | Gruppentanz mit sechs Paaren |
| 0:48 – 1:12 | Begrüßung durch Daniel Hartwich und Victoria Swarovski, Ankündigung der Jury |
| 1:12 – 1:58 | Einzug: Jorge González, Motsi Mabuse, Joachim Llambi |
| 1:58 – 2:08 | Frage nach Freiwilligen für das Quiz |
| 2:08 – 2:22 | Schwenk über das Publikum, Ende. In der Gesamtfassung bremst der Schwenk weich ab, das Publikum bewegt sich weiter, bis „Ich will mitmachen“ gedrückt wird |

## Ablauf Teil 2

| Zeit | Szene |
|---|---|
| 0:00 – 0:05 | Nicola meldet sich im Publikum |
| 0:05 – 0:25 | Die Moderatoren holen sie am Platz ab und begleiten sie zur Tanzfläche |
| 0:25 – 0:43 | Nicola stellt sich vor |
| 0:43 – 0:57 | Daniel: „Das darfst du jetzt unter Beweis stellen“, strenger Blick von Joachim Llambi |
| 0:57 – 1:10 | Der große Bildschirm fährt herunter, Quiz-Tafel füllt das Bild |
| Gesamtfassung ab 1:07 | Die Kamera fährt aus der Tafel zurück zu den Moderatoren, sie erklären die Regeln, dann geht es wieder in die Tafel hinein: Dort steht die erste Frage |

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
- `quiz/filmton.py`, `quiz/filme.py` – Ton und Videos der Gesamtfassung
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
ffmpeg -framerate 25 -i bilder/%05d.jpg -i ton.wav -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k film1.mp4
```

Für Teil 2: `tts.py <modellordner> stimmen2 0/1 script2.json`, `timeline.py stimmen2 script2.json timeline2.json`,
`music.py stimmen2 arbeit ton2.wav 2` und `src/film2.js` statt `src/film.js`.

Für das Quiz: `quiz/texte.py`, `tts.py <modellordner> stimmen3 0/1 script_quiz.json`, `timeline.py stimmen3 script_quiz.json timeline_quiz.json`,
`src/quizfilm.js` bündeln und mit 1280 × 720 rendern, `window.CLIPS` als `clips.json` speichern, dann `quiz/clips.py`, `quiz/klang.py` und
`quiz/bauen.py` oder `quiz/buch.py` (Aufrufe stehen jeweils oben in der Datei).

Für die Gesamtfassung gibt es zusätzliche Bilder: Mit `window.VERBUND=1` rendern `film.js` und `film2.js` die Nahtstellen ohne
Auf- und Abblende, mit `window.KAMERA=1` entsteht die Warteschleife. `window.uebergang('raus'|'rein', sekunden)` aus `quizfilm.js`
liefert die Kamerafahrten aus der Tafel heraus (3,6 s) und wieder hinein (2,4 s).

## Fremdbestandteile

Stimmen: Piper „Thorsten“, „Thorsten emotional“ und „Kerstin“ (CC0), „Eva“, „Ramona“, „Karlsson“ (Datensätze M-AILABS, freie Nutzung auch kommerziell; © 2017–2019 the original creators @ M-AILABS, © 2020 I. Celeste Aurora Solak) · Klänge: FluidR3 GM (MIT) · 3D: three.js (MIT) · Schriften: Great Vibes, Montserrat (OFL)
