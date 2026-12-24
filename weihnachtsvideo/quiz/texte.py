"""Alle gesprochenen Texte des Quiz. Schreibt audio/script_quiz.json.
Eintrag: (id, Sprecher, Text für die Einblendung, Aussprachehilfe oder None)"""
import json,os
L=[
# --- Einstieg ---
('i1','daniel','So, Nicola, jetzt wird es ernst. Zwanzig Fragen warten auf dich!',None),
('i2','victoria','Du tippst einfach auf die richtige Antwort, und unsere Jury entscheidet.',None),
('i3','daniel','Für mehr als achtzig Prozent der Punkte gibt es eine Krone. Eine echte! Also: echt gebastelt.','Für mehr als achtzig Prozent der Punkte gibt es eine Krone. Eine echte! Also, echt gebastelt.'),
# --- Kategorien ---
('c1','victoria','Jetzt geht es um unsere Profis. Die tanzen sogar beim Zähneputzen!',None),
('c2','daniel','Die Gewinner der Jahre! Ich war leider nie dabei. Mein Knie tanzt nur bei Regen.',None),
('c3','victoria','Jetzt geht es rund um die Show. Kleiner Tipp: Getanzt wird auch!',None),
('c4','daniel','Wer tanzte mit wem? Das ist wie ein Klassentreffen, nur mit mehr Glitzer!',None),
('c5','daniel','Wahr oder falsch? Da hat sogar unser Weihnachtsbaum eine Chance von fünfzig Prozent!','Wahr, oder falsch? Da hat sogar unser Weihnachtsbaum eine Schangse von fünfzig Prozent!'),
('c6','victoria','Jetzt kommen Rekorde und Kurioses. Daniel, du bist ausnahmsweise nicht gemeint!',None),
('c7','victoria','Wir schauen hinter die Kulissen. Bitte nicht über die Kabel tanzen!',None),
('c8','daniel','Das Leben neben dem Parkett! Ja, angeblich gibt es das.','Das Leben, neben dem Parkett! Ja, angeblich gibt es das.'),
('c9','daniel','Achtung, jetzt kommt eine Scherzfrage! Herr Llambi, bitte kurz weghören!','Achtung, jetzt kommt eine Scherzfrage! Herr Lambi, bitte kurz weghören!'),
# --- Lauf ---
('s1','victoria','Drei richtige hintereinander! Nicola, hast du heimlich geübt?',None),
('s2','daniel','Schon wieder richtig! Soll ich schon mal den Thron abstauben?',None),
('b1','victoria','Tief durchatmen, Nicola. Auch ein Walzer beginnt manchmal mit dem falschen Fuß.',None),
('b2','daniel','Kopf hoch, Nicola! Ich moderiere hier seit Jahren und weiß auch nicht alles.',None),
('b3','daniel','Kleiner Trost: Hinterher gibt es Plätzchen. Für alle!',None),
# --- Zwischenrufe ---
('g1','daniel','Nicola, du schwitzt ja gar nicht. Ich dafür umso mehr!',None),
('g2','victoria','Ganz Weimar drückt dir die Daumen. Goethe und Schiller übrigens auch!',None),
('g3','daniel','Das Publikum hält den Atem an. Bitte bald antworten, sonst kippen die um!',None),
('g4','victoria','Lass dir ruhig Zeit, Nicola. Herr Llambi übt solange das Lächeln.','Lass dir ruhig Zeit, Nicola. Herr Lambi übt solange das Lächeln.'),
('g5','daniel','Ich kenne die Antwort, aber ich verrate sie nicht. Na gut, ich kenne sie nicht.',None),
('z1','victoria','Die letzte Frage, Nicola! Noch einmal alles geben!',None),
# --- Halbzeit ---
('h0','victoria','Es ist Halbzeit, Nicola! Zehn Fragen sind geschafft. Schauen wir auf den Zwischenstand!',['Es ist Halbzeit, Nicola! Zehn Fragen sind geschafft. Schauen wir auf den Zwischenstand!']),
('h1','daniel','Das ist ja königlich! Die Krone wird schon poliert.',None),
('h2','daniel','Da geht noch was! Die Krone liegt in Reichweite, aber sie wackelt noch.',None),
('h3','daniel','Na ja, sagen wir es mal so: Die zweite Hälfte wird bestimmt noch besser!',None),
# --- Jury: richtig ---
('jr1','jorge','Richtig! Das war so elegant wie ein Flamingo auf Stöckelschuhen!',None),
('jr2','jorge','Bravo, richtig! Meine Federn zittern vor Freude!',None),
('jr3','jorge','Richtig! Das glitzert ja noch mehr als mein Kleiderschrank!',None),
('jr4','jorge','Richtig! So viel Wissen, und dann auch noch in Pink!',None),
('jr5','jorge','Das ist richtig! Ich schenke dir eine Feder. Aber nur eine kleine!',None),
('mr1','motsi','Ja, das ist richtig! Ich könnte auf dem Tisch tanzen!',None),
('mr2','motsi','Richtig! Nicola, du hast mein Herz erobert!',None),
('mr3','motsi','Das ist richtig! So viel Feuer, und so viel Gefühl!',None),
('mr4','motsi','Richtig! Komm her, lass dich drücken!',None),
('mr5','motsi','Jawohl, richtig! Genau so geht das, mit ganz viel Herz!',None),
('lr1','llambi','Richtig. Ich suche noch den Fehler, aber ich finde keinen.',None),
('lr2','llambi','Das ist richtig. Zehn Punkte. Gewöhn dich nicht daran.',None),
('lr3','llambi','Richtig. Das war sauber, präzise und ohne Wackler.',None),
('lr4','llambi','Richtig. Bitte sehr, ich habe gerade fast gelächelt.',None),
('lr5','llambi','Richtig. Es ist Weihnachten, aber diese Zehn hast du dir verdient.',None),
# --- Jury: falsch ---
('jw1','jorge','Falsch! Aber du hast wunderschön danebengelegen!',None),
('jw2','jorge','Leider falsch! Mir ist vor Schreck eine Feder ausgefallen!',None),
('jw3','jorge','Oh nein, falsch! Du bist gestolpert, aber mit ganz viel Glanz!',None),
('jw4','jorge','Das ist falsch! Kopf hoch, sonst rutscht die Frisur!',None),
('jw5','jorge','Falsch! Das wusste sogar mein Papagei. Und ich habe gar keinen!',None),
('mw1','motsi','Oh, das ist leider falsch. Aber dein Lächeln war eine Zehn!',None),
('mw2','motsi','Leider falsch! Aber egal, einmal schütteln, und weiter!',None),
('mw3','motsi','Das ist leider falsch. Von mir gibt es dafür eine dicke Umarmung!',None),
('mw4','motsi','Das war leider falsch. Aber neue Frage, neues Glück!',None),
('mw5','motsi','Falsch, mein Schatz! Aber du fällst mit so viel Gefühl!',None),
('lw1','llambi','Das ist falsch. Das war nichts. Null Punkte.',None),
('lw2','llambi','Das ist falsch. Da hat ja mein Taschenrechner mehr Rhythmus.',None),
('lw3','llambi','Leider falsch. Und nein, die Null ist kein Buchstabe.',None),
('lw4','llambi','Leider falsch. Ich habe schon Christbäume mit mehr Taktgefühl gesehen.',None),
('lw5','llambi','Das ist leider falsch. Aber immerhin: falsch mit Haltung.','Das ist leider falsch. Aber immerhin, falsch mit Haltung.'),
# --- Finale ---
('f0','victoria','Das waren zwanzig Fragen! Jetzt wird zusammengezählt.',None),
('k1','daniel','Mehr als achtzig Prozent! Nicola, du hast es geschafft!',None),
('k2','daniel','Königin kann ja jeder. Hiermit krönen wir dich zum König von Köln-Ostendorf!',['Königin kann ja jeder! Hiermit krönen wir dich zum König von Köln Ostendorf!','Königin kann ja jeder. Hiermit krönen wir dich, zum König von Köln Ostendorf!']),
('k2o','daniel','Königin kann ja jeder. Hiermit krönen wir dich zum König von Köln-Ossendorf!',['Königin kann ja jeder! Hiermit krönen wir dich zum König von Köln Ossendorf!','Königin kann ja jeder. Hiermit krönen wir dich, zum König von Köln Ossendorf!']),
('k3','nicola','Ich bin König! Weimar, ich komme mit Krone nach Hause!',None),
('k4','llambi','Majestät. Ich verneige mich. Einmal.',None),
('v1','victoria','So knapp an der Krone vorbei! Für uns bist du trotzdem königlich.',None),
('v2','daniel','Die Krone bleibt heute im Schrank. Aber die Plätzchen gehören dir!',None),
('v3','llambi','Üben, üben, üben. Und dann kommst du wieder.',None),
]
here=os.path.dirname(os.path.abspath(__file__))
json.dump([dict(id=i,who=w,t=0,show=s,text=p or s,ref=[s]+([] if p is None or isinstance(p,list) else [p])) for i,w,s,p in L],open(here+'/../audio/script_quiz.json','w'),ensure_ascii=False,indent=0)
print(len(L),'Zeilen')
