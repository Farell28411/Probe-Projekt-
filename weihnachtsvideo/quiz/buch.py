"""Baut das Quiz als interaktives Buch (EPUB 3, feste Seite) für die App „Bücher“ auf iPhone, iPad und Mac.
Aufruf: buch.py <clips.json> <mp4-ordner> <klangordner> <bilderordner> <schriftordner> <filmordner> <arbeitsordner> <ausgabe.epub>"""
import sys,os,re,json,base64,glob,shutil,subprocess,zipfile,datetime
cj,vd,kd,bd,fd,md,wd,out=sys.argv[1:9]; ext='mp4'; here=os.path.dirname(os.path.abspath(__file__)); W,H=896,504
tmp=wd+'/quelle.html'; os.makedirs(wd,exist_ok=True); subprocess.run([sys.executable,here+'/bauen.py',cj,vd,ext,kd,bd,fd,md,tmp],check=True,stdout=subprocess.DEVNULL)
h=open(tmp,encoding='utf-8').read(); O=wd+'/buch'; shutil.rmtree(O,ignore_errors=True)
for d in('META-INF','OEBPS/szenen','OEBPS/klang'): os.makedirs(f'{O}/{d}')
D=json.loads(re.search(r'id="daten">(.*?)</script>',h,re.S).group(1)); C=json.load(open(cj)); D['ordner']='szenen/'; D['klang']='klang/'; K=sorted(glob.glob(kd+'/*.mp3')); [shutil.copy(k,O+'/OEBPS/klang/') for k in K]; D['endung']='.'+ext; D.pop('bilder')
for n in('film1','warten','film2'): shutil.copy(f'{md}/{n}.mp4',O+'/OEBPS/szenen/')
shutil.copy(md+'/warten.jpg',O+'/OEBPS/szenen/')
for c in C: shutil.copy(f"{vd}/{c['id']}.{ext}",f"{O}/OEBPS/szenen/"); shutil.copy(f"{bd}/szenen/{c['id']}.jpg",f"{O}/OEBPS/szenen/")
ton=dict(re.findall(r'<script type="text/plain" id="(t_\w+)">([^<]*)</script>',h)); logik=h[h.rindex('<script>')+8:h.rindex('</script>')]; css=re.search(r'<style>(.*?)</style>',h,re.S).group(1)
def bloecke(s):   # Regeln für Hochformat/kleine Fenster entfernen, Querformat-Regeln immer gelten lassen
    i=0; r=''
    while True:
        m=re.compile(r'@media \((max-aspect-ratio:1/1|min-aspect-ratio:1/1|max-height:460px)\)\{').search(s,i)
        if not m: return r+s[i:]
        r+=s[i:m.start()]; k=m.end(); t=1
        while t: t+={'{':1,'}':-1}.get(s[k],0); k+=1
        if m.group(1).startswith('min'): r+=s[m.end():k-1]
        i=k
css=bloecke(css).replace('--u:min(1vw,1.778vh)',f'--u:{W/100}px').replace('position:fixed','position:absolute'); assert not re.search(r'[\d.]v[wh]\b',re.sub(r'url\([^)]*\)','',css))
css+=f"\nhtml,body{{width:{W}px;height:{H}px;margin:0;padding:0}}body{{position:relative;overflow:hidden;touch-action:manipulation}}#voll{{display:none}}h1{{font-size:{H*.24:.0f}px}}:root{{--rand:26px}}\n"
body=re.search(r'<body>(.*?)<script type="application/json"',h,re.S).group(1)
body=re.sub(r'<(img|input|br|meta)\b([^>]*?)/?>',r'<\1\2/>',body); body=body.replace('<video muted playsinline preload="auto">','<video muted="muted" playsinline="playsinline" preload="auto">').replace('&nbsp;','&#160;')
body=re.sub(r'<svg (?!xmlns)','<svg xmlns="http://www.w3.org/2000/svg" ',body); body=re.sub(r'(<img[^>]*?)alt="?"?/>',r'\1src="szenen/k3.jpg" alt=""/>',body)
# Medien und Daten stehen in einer eigenen Skriptdatei; die Logik liest sie über dieselben Kennungen wie in der HTML-Fassung
puffer='window.MEDIEN='+json.dumps({**ton,'daten':json.dumps(D,ensure_ascii=False)},ensure_ascii=False,separators=(',',':'))+';\n'
logik=logik.replace("const $=id=>document.getElementById(id),D=JSON.parse($('daten').textContent)","const $=id=>document.getElementById(id),D=JSON.parse(window.MEDIEN.daten)").replace("atob($(id).textContent.trim())","atob(window.MEDIEN[id])"); assert 'textContent.trim' not in logik
# Tippen auf der Seite soll nicht umblättern
logik+="\nfor(const n of ['touchstart','touchend','click','gesturestart'])document.body.addEventListener(n,e=>e.stopPropagation(),{passive:true});\n"
w=lambda p,s:open(f'{O}/{p}','w',encoding='utf-8').write(s)
w('mimetype','application/epub+zip'); w('OEBPS/stil.css',css); w('OEBPS/medien.js',puffer); w('OEBPS/logik.js',logik); shutil.copy(md+'/umschlag.jpg',O+'/OEBPS/umschlag.jpg')
w('META-INF/container.xml','<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
w('META-INF/com.apple.ibooks.display-options.xml','<?xml version="1.0" encoding="UTF-8"?>\n<display_options><platform name="*"><option name="fixed-layout">true</option><option name="interactive">true</option><option name="specified-fonts">true</option><option name="open-to-spread">false</option></platform></display_options>')
KOPF='<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="de" xml:lang="de">'
w('OEBPS/quiz.xhtml',f'{KOPF}<head><meta charset="utf-8"/><title>Let’s Dance: Weihnachtsgala mit Quiz</title><meta name="viewport" content="width={W}, height={H}"/><link rel="stylesheet" type="text/css" href="stil.css"/></head><body data-fest="{W}x{H}">{body}<script src="medien.js"></script><script src="logik.js"></script></body></html>')
w('OEBPS/nav.xhtml',f'{KOPF}<head><meta charset="utf-8"/><title>Inhalt</title></head><body><nav epub:type="toc"><h1>Inhalt</h1><ol><li><a href="quiz.xhtml">Let’s Dance: Weihnachtsgala mit Quiz</a></li></ol></nav></body></html>')
items=''.join(f'<item id="v_{c["id"]}" href="szenen/{c["id"]}.{ext}" media-type="video/{ext}"/><item id="b_{c["id"]}" href="szenen/{c["id"]}.jpg" media-type="image/jpeg"/>' for c in C)+''.join(f'<item id="k_{os.path.basename(k)[:-4]}" href="klang/{os.path.basename(k)}" media-type="audio/mpeg"/>' for k in K)+''.join(f'<item id="v_{n}" href="szenen/{n}.mp4" media-type="video/mp4"/>' for n in('film1','warten','film2'))+'<item id="b_warten" href="szenen/warten.jpg" media-type="image/jpeg"/>'
w('OEBPS/content.opf',f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id" xml:lang="de" prefix="rendition: http://www.idpf.org/vocab/rendition/# ibooks: http://vocabulary.itunes.apple.com/rdf/ibooks/vocabulary-extensions-1.0/">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">urn:uuid:b1c7d9f4-3e62-4a08-8d57-92f0a6e4c531</dc:identifier><dc:title>Let’s Dance: Weihnachtsgala mit Quiz (Fan-Trickfilm)</dc:title><dc:language>de</dc:language><meta property="dcterms:modified">{datetime.datetime.utcnow():%Y-%m-%dT%H:%M:%SZ}</meta><meta property="rendition:layout">pre-paginated</meta><meta property="rendition:orientation">landscape</meta><meta property="rendition:spread">none</meta><meta property="ibooks:specified-fonts">true</meta><meta name="cover" content="umschlag"/></metadata>
<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="quiz" href="quiz.xhtml" media-type="application/xhtml+xml" properties="scripted svg"/><item id="stil" href="stil.css" media-type="text/css"/><item id="medien" href="medien.js" media-type="text/javascript"/><item id="logik" href="logik.js" media-type="text/javascript"/><item id="umschlag" href="umschlag.jpg" media-type="image/jpeg" properties="cover-image"/>{items}</manifest>
<spine><itemref idref="quiz"/></spine></package>''')
import xml.dom.minidom as X
for p in('OEBPS/quiz.xhtml','OEBPS/nav.xhtml','OEBPS/content.opf','META-INF/container.xml'): X.parse(f'{O}/{p}')
if os.path.exists(out): os.remove(out)
with zipfile.ZipFile(out,'w') as z:
    z.write(O+'/mimetype','mimetype',zipfile.ZIP_STORED)
    for r,_,F in sorted(os.walk(O)):
        for f in sorted(F):
            p=os.path.join(r,f); a=os.path.relpath(p,O)
            if a!='mimetype': z.write(p,a,zipfile.ZIP_STORED if f.endswith((ext,'jpg','mp3')) else zipfile.ZIP_DEFLATED)
print(out,'%.1f MB'%(os.path.getsize(out)/1e6))
