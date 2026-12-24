{
const $=id=>document.getElementById(id),D=JSON.parse($('daten').textContent),warte=ms=>new Promise(r=>setTimeout(r,ms));
const NAMEN={daniel:'Daniel Hartwich',victoria:'Victoria Swarovski',nicola:'Nicola',jorge:'Jorge González',motsi:'Motsi Mabuse',llambi:'Joachim Llambi'};
const ANZAHL=20,JE=30,MAX=ANZAHL*JE,GRENZE=.8;
const misch=a=>{a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
const lager={lies(k){try{return JSON.parse(localStorage.getItem(k))}catch{return null}},schreib(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}};
/* ---------- Medien: liegen als Base64 in der Seite, werden erst bei Bedarf entpackt ---------- */
const bytes=id=>{const b=atob($(id).textContent.trim()),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u};
const urls={},film=id=>urls[id]??=D.ordner?D.ordner+id+D.endung:URL.createObjectURL(new Blob([bytes('v_'+id)],{type:D.typ}));
const standbild=id=>D.ordner?D.ordner+id+'.jpg':D.bilder[id];
/* ---------- Ton ----------
   Weg 1: Web Audio (sauber gemischt). iPhone und iPad schalten es im Stummmodus ab; dagegen helfen die Art "playback"
          und eine lautlose Audiodatei, die dauerhaft mitläuft.
   Weg 2: einfache Audio-Elemente. Reserve, falls Weg 1 nicht anläuft oder stumm bleibt. */
let laeuft=null;const K={f1:$('film1'),w:$('warten'),f2:$('film2')};
let ac=null,bus={},puffer={},schleife=null,aus=lager.lies('quizTonAus')===true,tonWeg=lager.lies('quizTonWeg')===2?2:1,frei=false,geprueft=false,probe=null;
const STILLE=(()=>{const n=11025,z=x=>String.fromCharCode(x&255,x>>8&255,x>>16&255,x>>>24);return'data:audio/wav;base64,'+btoa('RIFF'+z(36+n)+'WAVEfmt '+z(16)+'\x01\x00\x01\x00'+z(22050)+z(22050)+'\x01\x00\x08\x00data'+z(n)+'\x80'.repeat(n))})();
const E={};for(const k of ['leise','stimme','e0','e1','musik']){const a=E[k]=document.createElement('audio');a.preload='auto';a.setAttribute('playsinline','');a.marke=0}
E.leise.src=STILLE;E.leise.loop=true;
const klangUrl={},quelle=id=>klangUrl[id]??=D.klang?D.klang+id+'.mp3':URL.createObjectURL(new Blob([bytes('t_'+id)],{type:'audio/mpeg'}));
/* Muss direkt aus einem Fingertipp heraus aufgerufen werden, sonst sperrt iOS den Ton */
function tonAn(){try{if(navigator.audioSession)navigator.audioSession.type='playback'}catch{}
  E.leise.play()?.catch?.(()=>{});if(!frei){frei=true;for(const k of ['stimme','e0','e1','musik']){E[k].src=STILLE;E[k].play()?.catch?.(()=>{frei=false})}}
  if(!ac){const A=window.AudioContext||window.webkitAudioContext;if(A)try{ac=new A();const m=ac.createGain();m.gain.value=aus?0:1;m.connect(ac.destination);bus.haupt=m;for(const [k,v] of [['musik',.55],['effekt',.75],['stimme',1]]){const g=ac.createGain();g.gain.value=v;g.connect(m);bus[k]=g}}catch{ac=null}}
  if(ac&&ac.state!=='running')ac.resume()?.catch?.(()=>{});
  if(!geprueft){geprueft=true;setTimeout(()=>{if(tonWeg===1&&(!ac||ac.state!=='running'||ac.currentTime<.05)){tonWeg=2;if(probe)testen()}},1500)}}
const hol=id=>{if(tonWeg===2)return Promise.resolve(true);if(!ac)return Promise.resolve(null);return puffer[id]??=new Promise((ok,nein)=>{const b=bytes('t_'+id).buffer;const p=ac.decodeAudioData(b,ok,nein);if(p&&p.catch)p.catch(nein)}).catch(()=>{delete puffer[id];return null})};
let nummer=0;
async function spiel(id,wo='effekt',{laut=1,start=0}={}){
  if(tonWeg===2){const a=wo==='stimme'?E.stimme:E['e'+(nummer&1)],m=++nummer;a.marke=m;const los=()=>{if(a.marke!==m)return;a.src=quelle(id);a.muted=aus;a.volume=Math.min(1,laut*(wo==='stimme'?1:.6));a.play()?.catch?.(()=>{})};if(start>.05)setTimeout(los,start*1000);else los();return{stop(){if(a.marke===m){a.marke=0;a.pause()}}}}
  if(!ac)return null;const b=await hol(id);if(!b||b===true)return null;const s=ac.createBufferSource(),g=ac.createGain();g.gain.value=laut;s.buffer=b;s.connect(g).connect(bus[wo]);s.start(ac.currentTime+start);return{stop(f=.25){try{g.gain.setTargetAtTime(0,ac.currentTime,f/3);s.stop(ac.currentTime+f)}catch{}}}}
let schleifenWunsch=0;
async function musik(an){const w=++schleifenWunsch;if(!an){schleife?.stop(.6);schleife=null;return}if(schleife)return;
  if(tonWeg===2){const a=E.musik;a.src=quelle('denk');a.loop=true;a.muted=aus;a.volume=.45;a.play()?.catch?.(()=>{});schleife={stop(){a.pause()}};return}
  if(!ac)return;const b=await hol('denk');if(!b||b===true||w!==schleifenWunsch||schleife)return;const s=ac.createBufferSource(),g=ac.createGain();s.buffer=b;s.loop=true;s.loopStart=D.schleife[0];s.loopEnd=D.schleife[1];g.gain.value=0;g.gain.setTargetAtTime(1,ac.currentTime,.3);s.connect(g).connect(bus.musik);s.start(0,D.schleife[0]);schleife={stop(f){g.gain.setTargetAtTime(0,ac.currentTime,f/3);s.stop(ac.currentTime+f)}}}
const ducken=an=>{if(ac&&tonWeg===1)for(const [k,v] of [['musik',.55],['effekt',.75]])bus[k].gain.setTargetAtTime(an?v*.28:v,ac.currentTime,.08)};
function stumm(x){aus=x;for(const v of [K.f1,K.f2])v.muted=aus;lager.schreib('quizTonAus',aus);$('ton').classList.toggle('aus',aus);for(const k in E)if(k!=='leise')E[k].muted=aus;if(ac)bus.haupt.gain.setTargetAtTime(aus?0:1,ac.currentTime,.03)}
$('ton').classList.toggle('aus',aus);$('ton').onclick=()=>{tonAn();stumm(!aus)};
let probeNr=0;
function testen(){const n=++probeNr;probe?.stop?.(.05);probe=true;spiel('s_i1','stimme').then(p=>{if(n===probeNr)probe=p||true;else p?.stop(.05)});lager.schreib('quizTonWeg',tonWeg);$('tontext').textContent=`Tonweg ${tonWeg}: Hörst du Daniel? Wenn nicht, tippe noch einmal auf „Ton testen“.`}
$('tontest').onclick=()=>{if(probe)tonWeg=3-tonWeg;tonAn();stumm(false);testen()};
/* Nach Anrufen, Sperrbildschirm oder App-Wechsel weckt der nächste Tipp den Ton wieder auf */
for(const n of ['touchend','click'])document.addEventListener(n,()=>{if(!frei)return;if(ac&&ac.state!=='running')ac.resume()?.catch?.(()=>{});if(E.leise.paused)E.leise.play()?.catch?.(()=>{})},true);
document.addEventListener('visibilitychange',()=>{if(document.hidden)laeuft?.pause();if(!frei)return;if(document.hidden){ac?.suspend();for(const k in E)E[k].pause()}else{ac?.resume()?.catch?.(()=>{});E.leise.play()?.catch?.(()=>{});if(schleife&&tonWeg===2)E.musik.play()?.catch?.(()=>{})}});
const de=document.documentElement;if(!(de.requestFullscreen||de.webkitRequestFullscreen))$('voll').remove();else $('voll').onclick=()=>{const el=document.fullscreenElement||document.webkitFullscreenElement;const p=el?(document.exitFullscreen||document.webkitExitFullscreen).call(document):(de.requestFullscreen||de.webkitRequestFullscreen).call(de);p?.catch?.(()=>{})};
/* ---------- Bühne: spielt Szenen nacheinander ---------- */
/* ---------- Kino: Film 1, Knopf „Ich will mitmachen“, Film 2 mit dem Anfang des Quiz in einem Stück ---------- */
const kino=$('kino'),nenne=(ziel,who,text)=>{if(!who){ziel.replaceChildren();return}const b=document.createElement('b');b.textContent=NAMEN[who];ziel.replaceChildren(b,text)};
for(const k in K){K[k].setAttribute('webkit-playsinline','');K[k].muted=k==='w'||aus}K.f1.src=film('film1');
const kinoStart=v=>v.play()?.catch?.(e=>{if(e.name==='NotAllowedError')kino.classList.add('pause');else if(e.name!=='AbortError')v.panne?.()});
/* Spielt einen Film bis zum Ende. Ergebnis: 'ende', 'weg' (übersprungen) oder 'panne' (Gerät kann ihn nicht abspielen) */
const laufen=(v,{texte=[],sprung=0,beginn,fastEnde}={})=>new Promise(r=>{let dran=null,da=false;const fertig=x=>{clearInterval(uhr);clearTimeout(frist);v.onended=v.onerror=v.onplaying=v.onpause=v.panne=null;laeuft=null;kino.classList.remove('pause');nenne($('kspruch'));if(x==='weg')v.pause();r(x)};
  const uhr=setInterval(()=>{const t=v.currentTime;if(fastEnde&&v.duration-t<1.7){fastEnde();fastEnde=null}const c=texte.find(c=>t>=c.von&&t<c.bis)||null;if(c!==dran){dran=c;nenne($('kspruch'),c?.who,c?.text)}},80);const frist=setTimeout(()=>{if(!da&&v.readyState<2&&!kino.classList.contains('pause'))fertig('panne')},12000);
  laeuft=v;v.panne=()=>fertig('panne');v.onerror=()=>fertig('panne');v.onended=()=>fertig('ende');v.onpause=()=>{if(!v.ended)kino.classList.add('pause')};v.onplaying=()=>{kino.classList.remove('pause');if(!da){da=true;beginn?.()}};
  $('kweg').onclick=()=>{if(sprung&&v.currentTime<sprung-.2&&v.readyState>0){v.currentTime=sprung;if(v.paused)kinoStart(v)}else fertig('weg')};try{v.currentTime=0}catch{}kinoStart(v)});
kino.onclick=e=>{const v=laeuft;if(!v||e.target.closest('.knopf'))return;if(v.paused)kinoStart(v);else v.pause()};
/* Liefert true, wenn Begrüßung und Regeln schon im Film zu sehen waren */
async function vorfuehrung(){kino.className='an';for(const k in K)K[k].classList.toggle('vorn',k==='f1');
  await laufen(K.f1,{fastEnde:()=>musik(true),beginn:()=>setTimeout(()=>{for(const [k,id] of [['w','warten'],['f2','film2']])if(!K[k].src){K[k].src=film(id);K[k].load()}},1500)});K.w.poster=standbild('warten');
  for(const [k,id] of [['w','warten'],['f2','film2']])if(!K[k].src)K[k].src=film(id);
  await new Promise(r=>{K.w.onplaying=r;setTimeout(r,1500);K.w.play()?.catch?.(r)});K.w.onplaying=null;K.w.classList.add('vorn');K.f1.classList.remove('vorn');kino.classList.add('ruf');musik(true);
  return await new Promise(r=>{$('mitmachen').onclick=()=>{$('mitmachen').onclick=null;zweiterFilm().then(r)}})!=='panne'}
/* Muss noch im Fingertipp beginnen (sonst sperrt iOS den Ton), deshalb startet der Klick auf den Knopf den Film selbst */
function zweiterFilm(){kino.classList.remove('ruf');musik(false);return laufen(K.f2,{texte:D.kino.texte,sprung:D.kino.sprung,beginn:()=>{K.f2.classList.add('vorn');setTimeout(()=>{K.w.classList.remove('vorn');K.w.pause()},500)}})}
function kinoWeg(){if(!kino.classList.contains('an'))return;kino.classList.add('geht');kino.classList.remove('an');setTimeout(()=>{kino.className='';for(const k in K){K[k].pause();K[k].classList.remove('vorn')}},750)}
const V=[...document.querySelectorAll('#buehne video')];let vn=0,abbruch=null;for(const v of V)v.setAttribute('webkit-playsinline','');
$('weg').onclick=()=>abbruch?.();
/* Startet ein Video nicht, bleibt das Standbild stehen; Stimme und Untertitel laufen trotzdem. Nach zwei Pannen nur noch Standbilder. */
let pannen=0;
async function szene(liste){let weg=false;const halt=[];const stopp=new Promise(r=>abbruch=()=>{weg=true;r()});$('spruch').replaceChildren();
  for(const e of liste){if(weg)break;const {id,ton,begleit}=typeof e==='string'?{id:e}:e;const c=D.clips[id],v=V[vn^=1],alt=V[vn^1];let stimme=null,mitFilm=pannen<2;
    v.onended=v.onerror=v.onplaying=null;v.poster=standbild(id);if(mitFilm){v.src=film(id);try{v.currentTime=0}catch{}}
    const t=c.text?await Promise.race([hol('s_'+(ton||id)),stopp]):null;if(weg)break;
    if(mitFilm){await Promise.race([stopp,new Promise(r=>{let klar=false;const gut=()=>{if(!klar){klar=true;pannen=0;r()}},kaputt=()=>{if(!klar&&!weg){klar=true;pannen++;mitFilm=false;v.removeAttribute('src');v.load();r()}};
      v.onplaying=gut;v.onerror=kaputt;setTimeout(kaputt,4000);v.play()?.catch?.(kaputt)})]);v.onplaying=v.onerror=null;if(weg)break}
    $('buehne').classList.add('an');v.classList.add('vorn');alt.classList.remove('vorn');alt.pause();
    if(begleit)for(const [n,o] of begleit){if(tonWeg===2&&c.text&&(o.start||0)<c.n/25*.6)continue;const p=spiel(n,'effekt',o);halt.push(p)}
    if(c.text){ducken(true);const txt=(ton==='k2o')?D.k2o:c.text;const b=document.createElement('b');b.textContent=NAMEN[c.who];$('spruch').replaceChildren(b,txt);if(t)stimme=await spiel('s_'+(ton||id),'stimme',{start:Math.max(0,c.lead-(mitFilm?v.currentTime:0))})}else{ducken(false);$('spruch').replaceChildren()}
    const fertig=new Promise(r=>{v.onended=r;setTimeout(r,(c.n/25+(mitFilm?1.2:0))*1000)});await Promise.race([fertig,stopp]);if(weg)stimme?.stop(.12)}
  ducken(false);if(weg)for(const p of halt)p.then(q=>q?.stop(.4));abbruch=null;const B=$('buehne').classList;B.add('geht');B.remove('an');for(const v of V){v.onended=v.onerror=v.onplaying=null;v.pause()}setTimeout(()=>{B.remove('geht');if(!B.contains('an'))for(const v of V)v.classList.remove('vorn')},450)}
/* ---------- Anzeige ---------- */
const zeig=id=>{for(const s of document.querySelectorAll('.schirm'))s.classList.toggle('an',s.id===id);$(id).scrollTop=0};
const klick=id=>new Promise(r=>{const b=$(id);b.onclick=()=>{b.onclick=null;r(id)};if(matchMedia('(hover:hover)').matches)b.focus({preventScroll:true})});
async function zaehl(el,bis,latte){const t0=performance.now(),d=1500;await new Promise(r=>{const f=()=>{const u=Math.min(1,(performance.now()-t0)/d),e=1-(1-u)**3;el.textContent=Math.round(bis*e/10)*10;latte.style.width=Math.max(bis?3:0,100*bis/MAX*e)+'%';if(u<1)requestAnimationFrame(f);else{el.textContent=bis;r()}};f()})}
/* ---------- Spiel ---------- */
function waehle(){let gesehen=new Set(lager.lies('quizGesehen')||[]);let frei=D.fragen.filter(f=>!gesehen.has(f.n));let w=misch(frei).slice(0,ANZAHL);if(w.length<ANZAHL){const da=new Set(w.map(f=>f.n));w=misch([...w,...misch(D.fragen.filter(f=>!da.has(f.n))).slice(0,ANZAHL-w.length)]);gesehen=new Set()}for(const f of w)gesehen.add(f.n);lager.schreib('quizGesehen',[...gesehen]);return w}
/* Sprüche ohne Wiederholung; erst wenn alle dran waren, geht es von vorn los */
const stapel={};const zieh=(name,liste)=>{if(!stapel[name]?.length)stapel[name]=misch(liste);return stapel[name].pop()};
let letzter='';const urteil=ok=>{const j=misch(['j','m','l'].filter(x=>x!==letzter))[0];letzter=j;return zieh(j+ok,[1,2,3,4,5].map(n=>j+(ok?'r':'w')+n))};
function moderation(i,f,S){const l=S.folge,n=l.length;const seit=i-S.zuletzt;const nimm=id=>{S.zuletzt=i;S.war.add(id);return id};const neu=id=>!S.war.has(id);
  if(i===ANZAHL-1)return nimm('z1');if(i===0||i===ANZAHL/2)return null;
  if(n>=5&&l.slice(-5).every(Boolean)&&neu('s2'))return nimm('s2');if(n>=3&&l.slice(-3).every(Boolean)&&neu('s1'))return nimm('s1');
  if(n>=2&&!l[n-1]&&!l[n-2]&&seit>1){const b=['b1','b2','b3'].filter(neu);if(b.length)return nimm(misch(b)[0])}
  if(f.k===8&&neu('c9'))return nimm('c9');if(seit<2)return null;const c='c'+(f.k+1);if(neu(c)&&!S.kat.has(f.k))return nimm(c);if(seit<3)return null;const g=['g1','g2','g3','g4','g5'].filter(neu);return g.length?nimm(misch(g)[0]):null}
function kugeln(S,i){$('kugeln').replaceChildren(...Array.from({length:ANZAHL},(_,k)=>{const e=document.createElement('i');if(k<S.folge.length)e.className=S.folge[k]?'r':'f';else if(k===i)e.className='jetzt';return e}))}
async function frage(f,i,S){zeig('quiz');const q=$('quiz').classList;q.remove('neu');void $('quiz').offsetWidth;q.add('neu');musik(true);$('nr').textContent=`Frage ${i+1} von ${ANZAHL}`;$('kat').textContent=D.kategorien[f.k];$('punkte').textContent=S.punkte+' Punkte';kugeln(S,i);$('frage').textContent=f.q;$('erg').className='';
  const alle=f.f.length===1?['Wahr','Falsch']:misch([f.a,...f.f]);const box=$('antworten');box.className='';const wahl=await new Promise(r=>{box.replaceChildren(...alle.map((t,k)=>{const b=document.createElement('button'),s=document.createElement('span'),e=document.createElement('em');b.className='a';s.textContent='ABCD'[k];e.textContent=t;b.append(s,e);b.onclick=()=>r(k);return b}));S.taste=k=>k<alle.length&&r(k)});S.taste=null;
  const B=[...box.children];B.forEach(b=>b.disabled=true);B[wahl].classList.add('wahl');box.classList.add('blass');const ok=alle[wahl]===f.a;S.folge.push(ok);if(ok)S.punkte+=JE;spiel('tipp');musik(false);const wirbel=spiel('wirbel','effekt',{start:.12});const sz=urteil(ok);film(sz);hol('s_'+sz);await warte(1500);wirbel.then(w=>w?.stop(.15));
  await szene([{id:sz,begleit:ok?[['applaus',{laut:.55,start:.2}]]:[]},{id:ok?'pr':'pw',begleit:ok?[['richtig',{}],['applaus',{laut:.8}]]:[['falsch',{}]]}]);
  B.forEach((b,k)=>{b.classList.remove('wahl');if(alle[k]===f.a){b.classList.add('gut');b.firstChild.textContent='✓'}else if(k===wahl){b.classList.add('schlecht');b.firstChild.textContent='✗'}});kugeln(S,i);$('punkte').textContent=S.punkte+' Punkte';
  box.classList.add('fertig');$('erklaerung').textContent=f.e;const w=$('wert');w.className='wert'+(ok?'':' null');const plus=document.createElement('span');plus.className='plus';plus.textContent=ok?`Richtig! ${JE} Punkte`:'Leider falsch, 0 Punkte';w.replaceChildren(plus,...['Jorge','Motsi','Llambi'].map(n=>{const e=document.createElement('span'),b=document.createElement('b');e.className='tafel';b.textContent=ok?'10':'0';e.append(b,n);return e}));
  $('weiter').textContent=i===ANZAHL/2-1?'Zum Zwischenstand':i===ANZAHL-1?'Zum Ergebnis':'Nächste Frage';$('erg').className='an';$('erg').scrollIntoView({block:'nearest'});await klick('weiter')}
const richtige=S=>S.folge.filter(Boolean).length;const brauche=Math.floor(MAX*GRENZE/JE)+1;
async function halbzeit(S){musik(false);const r=richtige(S);await szene([{id:'h0',begleit:[['halbzeit',{laut:.55}]]}]);zeig('stand');$('st-titel').textContent='Zwischenstand';$('st-weiter').textContent='Weiter';$('st-von').textContent=`von ${MAX/2} möglichen Punkten, ${r} von ${ANZAHL/2} Fragen richtig`;const fehlt=brauche-r;$('st-text').textContent=fehlt<=0?'':fehlt<=ANZAHL/2?`Für die Krone brauchst du noch ${fehlt} richtige Antworten.`:'Die Krone ist heute außer Reichweite. Jetzt geht es um die Ehre!';spiel('richtig');await zaehl($('st-zahl'),S.punkte,$('st-latte'));await klick('st-weiter');await szene([r>=9?'h1':r>=7?'h2':'h3'])}
const krone=ort=>[{id:'k1',begleit:[['jubel',{laut:.6}]]},{id:'k2',ton:ort==='Ossendorf'?'k2o':undefined,begleit:[['kroenung',{laut:.8}],['jubel',{start:D.clips.k2.n/25-2.5}]]},'k3','k4',{id:'kz',begleit:[['jubel',{}]]}];
async function finale(S,ort){musik(false);const r=richtige(S),sieg=S.punkte>MAX*GRENZE;await szene([{id:'f0',begleit:[['spannung',{laut:.8}]]}]);zeig('stand');$('st-titel').textContent='Dein Ergebnis';$('st-weiter').textContent='Zur Entscheidung';$('st-von').textContent=`von ${MAX} Punkten, ${r} von ${ANZAHL} Fragen richtig`;$('st-text').textContent='';spiel('wirbel');await zaehl($('st-zahl'),S.punkte,$('st-latte'));$('st-text').textContent=`Das sind ${Math.round(100*S.punkte/MAX)} Prozent. Für die Krone brauchst du mehr als 80.`;await klick('st-weiter');
  if(sieg)await szene(krone(ort));else await szene([{id:r>=14?'v1':'v2',begleit:[['applaus',{laut:.6}],['trost',{laut:.7}]]},'v3']);
  zeig('ende');$('e-bild').src=sieg?D.bildSieg:D.bildTrost;$('e-bild').alt=sieg?'Nicola mit Krone und Königsmantel':'Nicola mit Daniel und Victoria';$('e-oben').textContent=sieg?'Hiermit ist amtlich gekrönt:':'Schön, dass du dabei warst!';$('e-name').textContent='Nicola';const ganz=document.createElement('span');ganz.className='ganz';ganz.textContent='Köln-'+ort;$('e-titel').replaceChildren(...(sieg?['König von ',ganz]:['Königin der Herzen']));$('e-punkte').textContent=`${S.punkte} von ${MAX} Punkten, ${r} von ${ANZAHL} Fragen richtig`;
  $('replay').style.display=sieg?'':'none';$('replay').onclick=()=>szene(krone(ort));return Promise.race([klick('nochmal'),klick('vonvorn')])}
async function partie(ort,erste,begruesst){const F=waehle(),S={punkte:0,folge:[],zuletzt:-1,war:new Set(),kat:new Set(),taste:null};window.S=S;letzter='';musik(false);
  if(!begruesst)await szene(erste?[{id:'i1',begleit:[['einzug',{laut:.8}],['applaus',{laut:.6}]]},'i2','i3']:[{id:'i1',begleit:[['einzug',{laut:.8}]]}]);
  kinoWeg();for(let i=0;i<ANZAHL;i++){const m=moderation(i,F[i],S);if(m)await szene([m]);S.kat.add(F[i].k);await frage(F[i],i,S);if(i===ANZAHL/2-1)await halbzeit(S)}return finale(S,ort)}
addEventListener('keydown',e=>{const k='1234abcd'.indexOf(e.key.toLowerCase());if(k>=0&&window.S?.taste&&!$('buehne').classList.contains('an'))window.S.taste(k%4);if(e.key==='Escape')abbruch?.()});
$('ort').value=lager.lies('quizOrt')||'Ostendorf';
async function abend(mitFilm){$('los').disabled=$('direkt').disabled=true;tonAn();probeNr++;probe?.stop?.(.05);probe=null;$('tontext').textContent=TONTEXT;spiel('tipp');for(const v of V)v.load();const ort=$('ort').value;lager.schreib('quizOrt',ort);const begruesst=mitFilm&&await vorfuehrung();
  for(let n=0;await partie(ort,n===0,begruesst&&n===0)!=='vonvorn';n++);zeig('start');$('los').disabled=$('direkt').disabled=false}
const TONTEXT=$('tontext').textContent;$('los').onclick=()=>abend(true);$('direkt').onclick=()=>abend(false);
/* ---------- Hintergrund: die Quiz-Tafel ---------- */
{const cv=$('bg'),fix=document.body.dataset.fest?.split('x').map(Number),c=cv.getContext('2d'),TAU=Math.PI*2,h1=n=>{const s=Math.sin(n*127.1+311.7)*43758.5453;return s-Math.floor(s)};const ruhig=matchMedia('(prefers-reduced-motion:reduce)');let W=0,H=0,dp=1,fest=null;
const flocke=(x,y,r,rot)=>{c.save();c.translate(x,y);c.rotate(rot);c.beginPath();for(let i=0;i<6;i++){c.rotate(TAU/6);c.moveTo(0,0);c.lineTo(0,r);for(const f of[.45,.72]){c.moveTo(0,r*f);c.lineTo(r*.2,r*(f+.17));c.moveTo(0,r*f);c.lineTo(-r*.2,r*(f+.17))}}c.stroke();c.restore()};
const groesse=()=>{dp=Math.min(1.5,devicePixelRatio||1);[W,H]=fix||[innerWidth,innerHeight];cv.width=W*dp;cv.height=H*dp;fest=null};
const mal=t=>{c.setTransform(dp,0,0,dp,0,0);const g=c.createRadialGradient(W/2,H*.45,10,W/2,H*.5,Math.hypot(W,H)*.55);g.addColorStop(0,'#9c1432');g.addColorStop(.45,'#5a0c2c');g.addColorStop(1,'#140a2c');c.fillStyle=g;c.fillRect(0,0,W,H);const R=Math.hypot(W,H)*.62;
  c.save();c.translate(W/2,H*.46);c.rotate(t*.05);const q=c.createRadialGradient(0,0,0,0,0,R);q.addColorStop(0,'rgba(255,190,110,.17)');q.addColorStop(1,'rgba(255,190,110,0)');c.fillStyle=q;c.beginPath();for(let i=0;i<18;i++){const a=i/18*TAU;c.moveTo(0,0);c.lineTo(Math.cos(a-.09)*R,Math.sin(a-.09)*R);c.lineTo(Math.cos(a+.09)*R,Math.sin(a+.09)*R)}c.fill();c.restore();
  c.lineCap='round';const n=Math.round(18+W*H/52000);for(let i=0;i<Math.min(44,n);i++){const s=h1(i*3.3);c.strokeStyle=`rgba(235,242,255,${.10+.20*s})`;c.lineWidth=1+1.1*s;flocke(((h1(i)*1.1+.02*Math.sin(t*.7+i))%1.1-.05)*W,((h1(i+.5)+t*(.018+.022*s))%1.15-.08)*H,(8+15*s)*Math.min(1.3,.55+W/2400),t*(s-.5)*.6+i)}
  const r=parseFloat(getComputedStyle(document.documentElement).fontSize)&&Math.min(W/100,H/100*1.778)*(W<H?1.6:1),m=1.5*r+4;c.strokeStyle='#e9bd62';c.lineWidth=Math.max(2,.4*r);c.strokeRect(m,m,W-2*m,H-2*m);c.lineWidth=Math.max(1,.13*r);const m2=m+Math.max(5,.95*r);c.strokeRect(m2,m2,W-2*m2,H-2*m2);
  const st=Math.max(18,2.6*r),nx=Math.round((W-2*m)/st),ny=Math.round((H-2*m)/st);let k=0;const a=Math.floor(t*4);const l=(x,y)=>{const on=(k+++a)%3===0;c.fillStyle=on?'#fff6d8':'#b97f34';c.beginPath();c.arc(x,y,Math.max(2.4,(on?.5:.36)*r),0,TAU);c.fill()};for(let i=0;i<nx;i++)l(m+(W-2*m)*i/nx,m);for(let i=0;i<ny;i++)l(W-m,m+(H-2*m)*i/ny);for(let i=0;i<nx;i++)l(W-m-(W-2*m)*i/nx,H-m);for(let i=0;i<ny;i++)l(m,H-m-(H-2*m)*i/ny)};
let zuletzt=0;const lauf=ms=>{requestAnimationFrame(lauf);if(ms-zuletzt<38||$('buehne').classList.contains('an')||$('kino').classList.contains('an')||document.hidden)return;if(ruhig.matches&&fest)return;zuletzt=ms;fest=1;mal(ruhig.matches?3:ms/1000)};addEventListener('resize',groesse);groesse();requestAnimationFrame(lauf)}
}
