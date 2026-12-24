# Winterglanz – Die große Weihnachts-Tanzgala

Eigenständiger 3D-Animationsfilm (rund 81 Sekunden, Full HD) über eine erfundene Tanzshow zur Weihnachtszeit.
Show, Studio, Musik und alle Personen sind frei erfunden. Keine reale Person oder Sendung wird dargestellt.

## Ablauf
1. Kamerafahrt durch das volle Studio, dazu der Gruppentanz (0–24 s)
2. Mila Sternberg und Jonas Lindgrün begrüßen das Publikum
3. Einzug der Jury: Valentin Papagallo, Rosalie Feuerstein, Konrad Adlerhorst
4. Die Jury nimmt am Pult Platz
5. Frage nach Freiwilligen für das Tanz-Quiz
6. Schwenk über das Publikum von einer Studioseite zur anderen

## Dateien
| Datei | Aufgabe |
|---|---|
| `ton.py` | Sprache, eigene Musik, Applaus, Zeitplan (`zeiten.json`) |
| `figuren.py`, `besetzung.py`, `ausduennen.py` | Figuren modellieren, besetzen, Netze verkleinern |
| `bilder.py`, `studio.py`, `stoffe.py` | Texturen, Bühnenbild, Materialien |
| `regie.py` | Choreografie, Kamera, Rendern mit Blender Cycles |
| `nachbearbeitung.py` | Lichtstrahlen, Glühen, Einblendungen, Schnitt mit Ton |

## Neu erzeugen
Benötigt Python 3.13 mit `bpy numpy scipy soundfile scikit-image opencv-python-headless pillow fast-simplification piper-tts`, dazu ffmpeg
und die deutschen Piper-Stimmen *kerstin-low* und *thorsten-low* (beide CC0).

    python ton.py <stimmen> arbeit/ton
    python besetzung.py arbeit/fig && python ausduennen.py arbeit/fig arbeit/figk
    python bilder.py arbeit/tex
    python regie.py arbeit arbeit/final 0-2021 896 3
    VOLL=1 python regie.py arbeit arbeit/final 1452-1566 896 3   # Jurypult ohne Zwischenbild-Interpolation
    python nachbearbeitung.py arbeit arbeit/final winterglanz.mp4

Texte stehen oben in `ton.py`, Namen und Aussehen in `besetzung.py`. Der Endrender braucht auf 4 CPU-Kernen knapp zwei Stunden.
