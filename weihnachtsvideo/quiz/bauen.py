"""Setzt das Quiz zu einer einzigen HTML-Datei zusammen.
Aufruf: bauen.py <clips.json> <videoordner> <endung mp4|webm> <klangordner> <bilderordner> <schriftordner> <filmordner> <ausgabe.html>
Der Filmordner enthält film1.mp4, warten.mp4, warten.jpg und film2.mp4 (siehe filme.py)."""
import sys,json,base64,os,glob
cj,vd,ext,kd,bd,fd,md,out=sys.argv[1:9]; here=os.path.dirname(os.path.abspath(__file__)); b64=lambda p:base64.b64encode(open(p,'rb').read()).decode(); R=lambda p:open(here+'/'+p,encoding='utf-8').read()
F=json.loads(R('fragen.json')); K=json.load(open(kd+'/klang.json')); C=json.load(open(cj)); T=json.loads(R('../audio/script_quiz.json'))
D=dict(kategorien=F['kategorien'],fragen=[{k:f[k] for k in('n','k','q','a','f','e')} for f in F['fragen']],clips={c['id']:dict(who=c['who'],n=c['n'],lead=c['lead'],text=c['text']) for c in C},typ={'mp4':'video/mp4','webm':'video/webm'}[ext],schleife=K['schleife'],k2o=next(t['show'] for t in T if t['id']=='k2o'),kino=json.load(open(md+'/kino.json')),bilder={'warten':'data:image/jpeg;base64,'+b64(md+'/warten.jpg')}|{c['id']:'data:image/jpeg;base64,'+b64(f"{bd}/szenen/{c['id']}.jpg") for c in C},bildSieg='data:image/jpeg;base64,'+b64(bd+'/sieg.jpg'),bildTrost='data:image/jpeg;base64,'+b64(bd+'/trost.jpg'))
ff=lambda fam,w,f,rng:"@font-face{font-family:'%s';font-weight:%s;font-display:block;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}"%(fam,w,b64(glob.glob(fd+'/'+f)[0]),rng)
LA='U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122'; LE='U+0100-02BA,U+1E00-1E9F'
css=ff('Great Vibes',400,'great-vibes/files/great-vibes-latin-400-normal.woff2',LA)+''.join(ff('Montserrat',w,f'montserrat/files/montserrat-{s}-{w}-normal.woff2',r) for w in(500,600,700) for s,r in(('latin',LA),('latin-ext',LE)))
med=''.join(f'<script type="text/plain" id="v_{n}">{b64(md+"/"+n+".mp4")}</script>\n' for n in('film1','warten','film2'))+''.join(f'<script type="text/plain" id="v_{c["id"]}">{b64(vd+"/"+c["id"]+"."+ext)}</script>\n' for c in C)+''.join(f'<script type="text/plain" id="t_{os.path.basename(p)[:-4]}">{b64(p)}</script>\n' for p in sorted(glob.glob(kd+'/*.mp3')))
h=R('vorlage.html').replace('/*FONTS*/',css).replace('/*DATEN*/',json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')).replace('<!--MEDIEN-->',med).replace('/*LOGIK*/',R('logik.js'))
open(out,'w',encoding='utf-8').write(h); print(out,'%.1f MB'%(os.path.getsize(out)/1e6))
