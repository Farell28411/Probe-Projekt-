/* Szenen für das Quiz: je gesprochener Zeile ein kurzer Clip. window.CLIPS = [{id,start,n}], window.grab(t) wie im Film */
import * as THREE from 'three';
import * as F from './film.js';import LINES from './timeline_quiz.json';
import {V,TAU,ss,lerp,clamp,wob,hash,glitterU} from './lib.js';import {makeNicola} from './cast.js';import {buildScreen,quizCard,SCR} from './screen.js';import {lane,blink} from './dance.js';import {JURY} from './set.js';import {makeCrown,makeCape,makePaddle} from './regalia.js';
const {talk,speaking,mixA,locW,seg,J}=F;const sin=Math.sin,cos=Math.cos;const FPS=25,LEAD=.32,TAIL=.62;
const JOKE='c1 c2 c3 c4 c5 c6 c7 c8 c9 g1 g3 g4 g5 i3'.split(' '),JOY='s1 s2 h1 k1 g2'.split(' '),SAD='b1 b2 b3 h3 v1 v2'.split(' '),TENSE='z1 f0 h0 i1'.split(' ');
/* --- Ablauf: alle Clips hintereinander auf einer Zeitachse --- */
export const CLIPS=[];{let t=0;const add=(id,who,d,l,mood)=>{const n=Math.round(d*FPS);if(l)l.t=t+LEAD;CLIPS.push({id,who,start:t,n,l,mood,d:n/FPS});t+=n/FPS};
  for(const l of LINES){if(l.id==='k2o')continue;const j=J.some(q=>q.id===l.who);const m=JOKE.includes(l.id)?'joke':JOY.includes(l.id)?'joy':SAD.includes(l.id)?'sad':TENSE.includes(l.id)?'tense':l.id==='k2'?'crown':l.id==='k3'?'king':/^.r\d/.test(l.id)?'right':/^.w\d/.test(l.id)?'wrong':'info';
    add(l.id,l.who,LEAD+l.d+(l.id==='k2'?2.6:m==='joke'||m==='joy'?.95:TAIL),l,m)}
  add('pr','jury',2.6,null,'right');add('pw','jury',2.4,null,'wrong');add('kz','alle',6.4,null,'party')}
F.setLines(CLIPS.filter(c=>c.l).map(c=>c.l));const DUR=CLIPS[CLIPS.length-1].start+CLIPS[CLIPS.length-1].d;
const clipAt=t=>{let c=CLIPS[0];for(const q of CLIPS)if(q.start<=t+1e-6)c=q;return c};
/* --- Moderation und Nicola --- */
const SPOT={nicola:[0,3.4,0],daniel:[-.80,3.30,.34],victoria:[.70,3.42,-.40]};let N,scr,crown,cape,pads;
const GD=[[.31,-.05,.38],[.26,-.06,.42],[.33,.02,.35],[.30,.08,.35],[.24,-.14,.41]],GV=[[.20,-.08,.34],[.24,.05,.32],[.14,-.12,.38],[.25,-.14,.33]];
const crownBase=()=>{const m=N.head.matrixWorld.clone();const o=V(0,.108,-.014).applyMatrix4(m);const q=new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(m));return{o,q}};
function pose0(who,t,hw){const [x,z,yaw]=SPOT[who];return{x,z,y:0,yaw,t,vx:0,vz:0,spin:0,hx:0,hy:0,pel:[0,0,0],ch:[0,0,0],hd:[0,0,0],fL:{x:x+cos(yaw)*hw,z:z-sin(yaw)*hw+.02,y:0,yaw:yaw+.16},fR:{x:x-cos(yaw)*hw,z:z+sin(yaw)*hw-.02,y:0,yaw:yaw-.16}}}
const landT=c=>c.start+LEAD+(c.l?c.l.d:0)+.15;
function host(f,who,t,c){const D=who==='daniel',s=D?1:2,T=talk(who,t),sp=speaking(who,t),e=T.on?T.o:0,u=t-c.start;const p=pose0(who,t,D?.11:.075);const w1=wob(t*2.1,s),w2=wob(t*2.6,s+5);
  const end=c.l?LEAD+c.l.d:c.d;const lg=(c.mood==='joke'||c.mood==='joy'?ss(end-.25,end+.1,u):0)*(D&&c.who==='daniel'?.7:1)+(c.mood==='party'?.8:0);
  let look=(D?.55:-.52),pitch=0;const other=speaking(D?'victoria':'daniel',t);look=lerp(look,D?.62:-.60,other);look=lerp(look,D?.10:-.08,sp*(.40+.35*sin(t*.9+s*2+hash(c.start)*6)));if(c.mood==='party')look=.3*sin(t*1.3+s*2);
  p.hd=[look+.06*wob(t*1.1,s),pitch+.05*sin(t*3.1+s)*sp+.05*e*sp-.05*lg*sin(t*15),.05*wob(t*.8,s+3)+(D?.03:-.05)];p.ch=[look*.28,.008*sin(t*1.9+s)+.05*lg,.02*sin(t*.7+s)];p.hx=.02*sin(t*.55+s*2);
  const m=clamp(sp);const mic=mixA([.16,-.27,.27],[.055,-.055,.255],m);let free=mixA([.255,-.44,.14],[.30+.05*w1,-.18+.07*w2,.33+.05*w1],m);
  if(c.l&&c.who===who){const g=D?GD:GV,k=Math.floor(hash(c.start*1.7+s)*g.length),L=c.l.d;const q=(a,b,x)=>{free=mixA(free,mixA(x,[x[0]+.04*w1,x[1]+.05*w2,x[2]],1),ss(LEAD+a*L-.3,LEAD+a*L+.05,u)*(1-ss(LEAD+b*L,LEAD+b*L+.4,u)))};q(.06,.42,g[k]);q(.55,.95,g[(k+2)%g.length])}
  if(c.mood==='party'){free=[.40+.05*sin(t*8+s),.42+.03*sin(t*7),.16]}
  if(D){p.hR=[-mic[0],mic[1],mic[2]];p.hL=free;p.pL=lerp(0,-1.2,m*.7)}else{p.hL=mic;p.hR=[-free[0],free[1],free[2]];p.pR=lerp(0,1.2,m*.7)}
  if(D)f.card.visible=!['crown','king','party'].includes(c.mood);f.give=0;if(c.mood==='king'&&!D){f.give=1;const q=N.mouth;p.yaw-=.42;p.hL=[...[q.x+.19,q.y-.17,q.z+.13]];p.hL={w:p.hL,l:mic,k:1}}
  if(c.mood==='crown'){const k=1-ss(landT(c)+.05,landT(c)+.55,t);const y=crown.position.y+.035;const w=D?[-.122,y,3.405]:[.122,y,3.395];if(D)p.hL={w,l:free,k};else p.hR={w,l:p.hR,k};p.eL=p.eR=.25;p.hd[1]-=.10*k;p.hd[0]=lerp(p.hd[0],D?.62:-.62,k*.8);p.yaw+=(D?.16:-.12)*k}
  p.face={smile:lerp(.68,.44,T.on)+.4*lg+(D?0:.12)-(c.mood==='sad'?.18*(1-m):0),open:T.on?T.o*.62:lg*.5,wide:T.on?T.w*.9:.3,brow:.35+.8*e*(.5+.5*sin(t*2.3))+(c.mood==='sad'?.3:0),blink:blink(t,s*4),gx:clamp(look*.3,-.5,.5),gy:0,squint:.5*lg};
  f.micAim=null;f.pose(p);f.head.updateMatrixWorld(true);const mouth=V(0,-.062,.125).applyMatrix4(f.head.matrixWorld);let aim=mouth.lerp(f.C.clone().add(V(0,.30,0)).add(V(sin(p.yaw)*.55,0,cos(p.yaw)*.55)),1-m);if(f.give)aim=N.mouth.clone();f.micAim=aim;if(f.o.tick)f.o.tick(f,p)}
function nicola(f,t,c){const s=9,T=talk('nicola',t),sp=speaking('nicola',t),e=T.on?T.o:0,u=t-c.start,end=c.l?LEAD+c.l.d:c.d;const p=pose0('nicola',t,.075);const king=['crown','king','party'].includes(c.mood)||c.id==='k4';
  const sD=speaking('daniel',t),sV=speaking('victoria',t);let look=.12*sin(t*.9),pitch=0;look=lerp(look,-.62,sD);look=lerp(look,.58,sV);look=lerp(look,.12+.22*sin(t*1.1),sp);
  const lg=c.mood==='joke'?ss(end-.3,end+.05,u):c.mood==='joy'||c.mood==='party'?.8:0;let L=[.06,-.30,.24],R=[-.05,-.31,.25],jump=0;const wv=.06*sin(t*12);
  if(c.mood==='joy'){const q=ss(end*.35,end*.5,u);const B=.5-.5*cos(t*TAU*2.2);L=mixA(L,[.03+.12*B,-.02,.32],q);R=mixA(R,[-.03-.12*B,-.02,.32],q);jump=q*Math.abs(sin(t*7.5))}
  if(c.mood==='tense'){const q=ss(.2,.7,u);L=mixA(L,[.05,.01,.22],q);R=mixA(R,[-.05,0,.22],q)}
  if(c.mood==='sad'){const q=1-ss(end*.55,end*.85,u);pitch=.26*q;R=mixA(R,[-.03,.10,.19],q*.9)}
  if(c.mood==='crown'){const l=landT(c),q=ss(l+.3,l+.8,t);pitch=.10*(1-ss(l,l+.4,t));look*=.25;L=mixA([.05,-.06,.20],[.36,.10,.24],q);R=mixA([-.05,-.08,.20],[-.36,.10,.24],q);jump=.6*q*Math.abs(sin(t*7))}
  if(c.mood==='king'){L=mixA([.30,-.12,.32],[.05,-.06,.19],ss(end*.5,end*.65,u));R=[-.30+wv*.4,.20+.03*sin(t*5),.24]}
  if(c.mood==='party'){L=[.34+wv,.50,.12];R=[-.34+wv,.50,.12];jump=Math.abs(sin(t*6.5));look=.35*sin(t*1.2)}
  if(c.mood==='joke'){const q=lg;R=mixA(R,[-.04,.02,.20],q*.8)}
  p.hy=.030*jump;p.hd=[look,pitch+.05*e*sp-.05*lg*sin(t*15)*(c.mood==='crown'?0:1),.06*wob(t*.9,s)*(king?.4:1)];p.ch=[look*.22,.008*sin(t*2+s)+.05*lg,.02*sin(t*.8)];p.hx=.02*sin(t*.8);p.hL=L;p.hR=R;p.eL=p.eR=.2;
  p.face={smile:c.mood==='sad'?lerp(.1,.8,ss(end*.55,end*.85,u)):lerp(.85,.55,T.on)+.25*lg,open:T.on?T.o*.62:.42*lg+(c.mood==='crown'?.4*ss(landT(c),landT(c)+.3,t):0),wide:T.on?T.w*.9:.5,brow:.5+.5*e+(c.mood==='tense'||king?.7:0)+(c.mood==='sad'?.4:0),blink:blink(t,s),gx:clamp(look*.3,-.5,.5),gy:0,squint:.4*lg};
  f.pose(p);f.head.updateMatrixWorld(true);f.mouth=V(0,-.062,.125).applyMatrix4(f.head.matrixWorld);
  crown.visible=king;cape.G.visible=king;if(king){cape.update(f,p,t);const b=crownBase();crown.quaternion.copy(b.q);crown.position.copy(b.o);if(c.mood==='crown'){const k=1-ss(c.start+LEAD+c.l.d*.42,landT(c),t);crown.position.y+=.17*k+.012*k*sin(t*3);crown.position.z+=.02*k}}}
/* --- Jury --- */
const PD={jorge:0,motsi:.12,llambi:.42};
const tweak=(id,t,c)=>(p,f)=>{const s={jorge:3,motsi:5,llambi:7}[id],r={x:JURY.seatX,z:J.find(j=>j.id===id).z,yaw:-Math.PI/2},u=t-c.start,me=c.who===id,T=talk(id,t),sp=speaking(id,t),e=T.on?T.o:0,ok=c.mood==='right',L=c.l?c.l.d:1;const w1=wob(t*2.2,s),w2=wob(t*2.7,s+4);
  const rest=[locW(r,.2,1.03,.5),locW(r,-.2,1.03,.5)];const look=me?.30*sin(t*.8+hash(c.start)*6)*(1-sp*.4):(id==='jorge'?-.3:id==='llambi'?.35:.0);
  p.hd=[look+.05*w1,.02+.06*e*sp,.05*wob(t*.8,s+1)];p.ch=[look*.25,.02+.008*sin(t*1.8+s),.02*wob(t*.6,s+2)];
  const W=(l,k=1)=>({w:rest[l[0]>0?0:1],l,k:1-k});
  if(id==='jorge'){p.face={smile:lerp(ok?1:.35,.5,T.on),open:T.on?T.o*.66:(ok?.25:.1),wide:T.on?T.w:.7,brow:ok?1:.7,blink:blink(t,s)};p.hd[2]+=.12*sin(t*2.3);if(me){const q=ss(.15,.5,u)*(1-ss(LEAD+L+.15,LEAD+L+.6,u));if(ok){p.hL=W([.46+.05*w1,.26+.10*sin(t*4.2),.22],q);p.hR=W([-.42+.04*w2,.10-.08*sin(t*4.2),.30],q)}else{p.hR=W([-.20+.03*w1,.14+.04*w2,.24],q);p.hL=W([.36+.04*w2,-.08+.05*w1,.34],q);p.hd[1]+=.06}p.ch[2]+=.05*sin(t*2.1)}}
  if(id==='motsi'){p.face={smile:lerp(ok?1:.4,.55,T.on),open:T.on?T.o*.7:(ok?.3:.05),wide:T.on?T.w:.8,brow:ok?.9:.8,blink:blink(t,s)};if(me){const q=ss(.1,.45,u)*(1-ss(LEAD+L+.2,LEAD+L+.65,u));if(ok){const h=.5+.5*sin(t*6.2);p.hL=W([.36+.03*w1,.20+.16*h,.24],q);p.hR=W([-.36+.03*w2,.20+.16*(1-h),.24],q);p.ch[2]+=.07*sin(t*3.2);p.ch[1]+=.03}else{p.hL=W([.05,-.02+.03*w1,.24],q);p.hR=W([-.34+.05*w2,-.02+.05*w1,.36],q);p.hd[2]+=.08}}}
  if(id==='llambi'){const sm=ok?ss(LEAD+L*.75,LEAD+L,u)*.7:0;p.face={smile:-.2+(T.on?.15:0)+sm,open:T.on?T.o*.55:0,wide:T.on?T.w*.8:.3,angry:(ok?.2:.55)-.2*sm,brow:-.15+1.0*sm,squint:.35,blink:blink(t,s)};if(me){const q=ss(.25,.6,u)*(1-ss(LEAD+L+.1,LEAD+L+.55,u));if(ok)p.hR=W([-.22+.03*w1,-.02+.05*w2,.36],q);else{p.hR=W([-.27,.00+.04*sin(t*5),.36],q);p.hd[0]+=.10*sin(t*4.5)*(1-ss(.9,1.3,u))}}
    if(c.id==='k4'){const b=ss(LEAD+L*.42,LEAD+L*.62,u)*(1-ss(LEAD+L*.92,LEAD+L+.3,u));p.ch[1]+=.42*b;p.hd[1]+=.30*b;p.hd[0]*=1-b;p.hR=W([-.06,-.08,.18],ss(.3,.7,u));p.face.smile+=.4;p.face.angry=.05}}
  // Punktetafeln
  const P=pads[id];P.r.visible=P.w.visible=false;if(c.who==='jury'){const g=ok?P.r:P.w,k=ss(.15+PD[id]*(ok?1.4:.9),.55+PD[id]*(ok?1.4:.9),u);g.visible=k>.02;const jig=id==='llambi'?0:.018*sin(t*9+s)*(ok?1:0);const y=lerp(.72,f.C.y+.20,k)+jig;const c3=locW(r,-.37,y,.32);g.position.set(...c3);g.rotation.set(0,-Math.PI/2,.06*sin(t*3+s)*(ok?1:.3));const hand=locW(r,-.37,y-.30,.31);p.hR={w:hand,l:[-.2,-.3,.3],k:1};p.eR=.35;
    if(ok&&id!=='llambi')p.hL={w:rest[0],l:[.38+.04*sin(t*8+s),.34,.18],k:1-ss(.5,.9,u)};if(!ok){p.hd[1]+=.10*ss(.5,.9,u);p.face.smile=id==='llambi'?-.4:.05}else if(id!=='llambi')p.face.open=.45;else{p.face.smile=.25*ss(1.4,1.8,u);p.hd[0]+=.12*sin(u*7)*(1-ss(.6,1,u))}}};
/* --- Kamera --- */
const camD=[seg([.45,1.57,5.95],[.36,1.55,5.70],[-.42,1.47,3.4],[-.42,1.47,3.4],28),seg([-.10,1.56,6.0],[-.16,1.54,5.75],[-.40,1.46,3.4],[-.40,1.46,3.4],28),seg([.1,1.55,6.9],[.05,1.53,6.55],[-.05,1.40,3.4],[-.05,1.40,3.4],31)];
const camV=[seg([-.42,1.56,5.95],[-.34,1.54,5.70],[.36,1.45,3.4],[.36,1.45,3.4],28),seg([.05,1.55,6.0],[.12,1.53,5.75],[.36,1.44,3.4],[.36,1.44,3.4],28),seg([-.1,1.55,6.9],[-.05,1.53,6.55],[.0,1.40,3.4],[.0,1.40,3.4],31)];
const camJ={jorge:seg([6.35,1.62,-1.35],[6.6,1.60,-1.45],[9.9,1.40,-1.80],[9.9,1.42,-1.80],27,25),motsi:seg([6.4,1.55,-.35],[6.65,1.52,-.25],[9.9,1.33,0],[9.9,1.36,0],22.5,21),llambi:seg([6.4,1.60,1.45],[6.65,1.56,1.55],[9.9,1.34,1.80],[9.9,1.37,1.82],22.5,21)};
function camera(c,u,i){if(c.id==='k2')return seg([.15,1.62,6.6],[-.05,1.66,5.35],[0,1.50,3.4],[0,1.66,3.4],30,27)(ss(0,1,u)*.6+u*.4);if(c.id==='k3')return seg([-.35,1.52,6.0],[-.22,1.52,5.6],[.10,1.48,3.4],[.08,1.50,3.4],26,25)(u);if(c.id==='kz'){const e=ss(0,1,u)*.5+u*.5;return{p:[lerp(-.6,.5,e),lerp(1.4,3.0,e),lerp(6.2,10.2,e)],l:[0,lerp(1.5,1.75,e),lerp(3.4,1.5,e)],f:lerp(33,42,e)}}
  if(c.who==='jury')return seg([4.75,1.62,.16],[5.0,1.60,0],[9.9,1.36,-.16],[9.9,1.38,-.16],34,33)(u);if(camJ[c.who])return camJ[c.who](u);const L=c.who==='daniel'?camD:camV;return L[i%3](u)}
/* --- Übergänge ohne Schnitt: 'raus' = von der Quiz-Tafel zurück zu den Moderatoren (endet genau auf dem ersten Bild von i1),
   'rein' = nach i3 wieder in die Tafel hinein, Titel und Kugeln verschwinden; danach steht dort die erste Frage --- */
export const RAUS=3.6,REIN=2.4,HALT=.3;const FIT={p:[0,SCR.y,SCR.z+.07+SCR.h/2/Math.tan(17.5*Math.PI/180)],l:[0,SCR.y,SCR.z],f:35};
const richt=c=>{const d=[0,1,2].map(i=>c.l[i]-c.p[i]),n=Math.hypot(...d);return{n,yaw:Math.atan2(d[0],-d[2]),pit:Math.asin(d[1]/n)}};
const flug=(A,B,M,u)=>{const C=new THREE.CatmullRomCurve3([A.p,...M,B.p].map(p=>V(...p)),false,'centripetal');const e=u*u*u*(u*(6*u-15)+10),p=C.getPoint(e),a=richt(A),b=richt(B),y=lerp(a.yaw,b.yaw,e),q=lerp(a.pit,b.pit,e),n=lerp(a.n,b.n,e);/* gleicher Blickabstand wie in der Szene, sonst wackelt die Kamera an der Naht anders */return{p:[p.x,p.y,p.z],l:[p.x+sin(y)*cos(q)*n,p.y+sin(q)*n,p.z-cos(y)*cos(q)*n],f:lerp(A.f,B.f,e)}};
/* Uhr der Tafel beim Herausfahren: beginnt mit derselben Strahlenstellung wie Film 2 bei 67,0 s und läuft in die Uhr von i1 ein */
const TAFEL0=67.0-20*TAU/18/.10;const tafelUhr=x=>{const u=x/RAUS;return lerp(TAFEL0+x,x-RAUS,ss(0,1,u))};
let UE=null;
async function init(w,h){await F.init(w,h);N=makeNicola();F.scene.add(N.root);scr=buildScreen(F.scene);crown=makeCrown();cape=makeCape();F.scene.add(crown,cape.G);pads={};for(const j of J){pads[j.id]={r:makePaddle('10',true),w:makePaddle('0',false)};F.scene.add(pads[j.id].r,pads[j.id].w)}F.D.forEach(f=>f.root.visible=true)}
function draw(t){const c=UE?UE.c:clipAt(t),i=CLIPS.filter(q=>q.who===c.who).indexOf(c),u=clamp((t-c.start)/c.d);const {S,L,cam,crowd,H,JU,D}=F;const jy=c.who==='jury'||!!camJ[c.who];const k=UE?UE.k:camera(c,u,i);F.setCam(k,t);glitterU.t.value=t;S.update(t,0);S.snow.uniforms.h.value=F.H0;S.snow.uniforms.k.value=.7;
  const burst=c.id==='k2'?landT(c)+.1:c.id==='kz'?c.start-1.2:c.id==='k3'?c.start-3.5:1e9;S.confetti(t-burst);scr.G.visible=!jy;if(!jy)scr.update(UE?UE.uhr:t,1,UE?UE.karte:1);
  nicola(N,t,c);host(H.daniel,'daniel',t,c);if(c.mood==='king'){nicola(N,t,c)}host(H.victoria,'victoria',t,c);
  const cs={clap:0,cheer:0,beat:t*3.4,sync:false,vol:0,look:jy?[9.9,1,0]:[0,1,3.4],t0:-9};if(c.mood==='right'){cs.clap=.75;cs.cheer=.12}if(c.mood==='joy'||c.id==='k4'){cs.clap=.8;cs.cheer=.2}if(c.mood==='crown'){const q=ss(landT(c)-.1,landT(c)+.4,t);cs.clap=.9*q;cs.cheer=.5*q}if(c.mood==='king'||c.mood==='party'){cs.clap=.9;cs.cheer=.55}
  D.forEach((f,q)=>f.pose(lane(q,t,{clap:cs.clap>.1,beat:t*1.7+q*.13,look:jy?[9.9,1,0]:[0,1,3.4]})));for(const id in pads)pads[id].r.visible=pads[id].w.visible=false;J.forEach(j=>F.jury(JU[j.id],j,t+300,tweak(j.id,t,c)));
  L.key.intensity=jy?250:290;L.key.angle=.74;if(jy){L.key.position.set(0,8.5,3.5);L.key.target.position.set(9.8,0,0)}else{L.key.position.set(2.5,9.4,12.5);L.key.target.position.set(0,0,1.5)}L.rim.intensity=190;L.rim.target.position.set(0,0,2.5);L.mid.intensity=26;L.wash.color.setHSL(.93,.9,.6);L.wash.intensity=30;L.wash.target.position.set(1,0,0);const party=c.mood==='party'||c.mood==='crown'?1:.2;S.beams.forEach((m,q)=>{const sp=lerp(.35,.9,party);m.rotation.set(.45*sin(t*sp+q*1.3)-.2*cos(q),0,.5*cos(t*sp*.8+q*2.1));m.material.uniforms.c.value.setHSL([.10,.60,.95][q%3],.8,.62);m.material.uniforms.k.value=.16});
  crowd.update(cam,t,cs);F.present(k,t,false,1,1);if(UE&&UE.voll>0){tafel.width=F.W0;tafel.height=F.H0;quizCard(tafel.getContext('2d'),F.W0,F.H0,UE.uhr,UE.karte);F.ctx.save();F.ctx.globalAlpha=UE.voll;F.ctx.drawImage(tafel,0,0);F.ctx.restore()}}
const tafel=document.createElement('canvas');
/* x = Sekunden seit Beginn des Übergangs */
function uebergang(art,x){const nur=['i1','i2','i3'].map(id=>CLIPS.find(c=>c.id===id));F.setLines(nur.map(c=>c.l));const [a,,b]=nur;
  if(art==='raus'){UE={c:a,uhr:tafelUhr(x),karte:1,voll:1-ss(0,HALT,x),k:flug(FIT,camera(a,0,0),[[.05,3.55,2.2],[.25,2.75,4.7]],clamp((x-HALT*.6)/(RAUS-HALT*.6)))};draw(x-RAUS)}
  else{const E=camera(b,1,1),t=b.start+b.d+x;UE={c:b,uhr:t,karte:lerp(1,.01,clamp((x-.75)/1.35)),voll:ss(REIN-.45,REIN-.15,x),k:flug(E,FIT,[[.12,2.5,5.0],[.05,3.45,2.4]],clamp(x/(REIN-.2)))};draw(t)}
  UE=null;F.setLines(CLIPS.filter(c=>c.l).map(c=>c.l))}
window.uebergang=async(art,x,q=.94)=>{uebergang(art,x);return F.out.toDataURL('image/jpeg',q).split(',')[1]};
let R0=0;window.CLIPS=CLIPS.map(c=>({id:c.id,who:c.who,start:c.start,n:c.n,lead:c.l?LEAD:0,text:c.l?c.l.text:''}));window.DUR=DUR;window.init=init;window.schild=F.schildTest(draw);window.shot=async(w,h,t,q=.92)=>{if(!R0){await init(w,h);R0=1}draw(t);return F.out.toDataURL('image/jpeg',q)};
window.clipShot=async(w,h,id,f,q)=>{const c=CLIPS.find(c=>c.id===id);return window.shot(w,h,c.start+c.d*f,q)};
window.grab=async(t,q)=>{draw(t);const b=await new Promise(z=>F.out.toBlob(z,'image/jpeg',q));const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode.apply(null,a.subarray(i,i+32768));return btoa(s)};
/* Prüfung: kleinster Abstand der Moderatorenhände (Handfläche und Fingerspitzen) zu Nicolas Kopf und Oberkörper */
window.abstand=async()=>{if(!R0){await init(320,180);R0=1}const E=[];for(const c of CLIPS){if(c.who==='jury'||camJ[c.who])continue;const r={id:c.id};for(const who of['daniel','victoria'])r[who]=[9,9];for(let u=0;u<c.d;u+=.08){const t=c.start+u;nicola(N,t,c);host(F.H.daniel,'daniel',t,c);if(c.mood==='king')nicola(N,t,c);host(F.H.victoria,'victoria',t,c);const kopf=V(0,0,0).applyMatrix4(N.head.matrixWorld),hals=N.N.clone(),br=N.C.clone();for(const who of['daniel','victoria'])for(const i of[0,1]){const m=F.H[who].hand[i].matrix;for(const y of[0,-.09,-.17]){const p=V(0,y,0).applyMatrix4(m);r[who][0]=Math.min(r[who][0],p.distanceTo(kopf));const k=clamp((p.y-br.y+.25)/(hals.y-br.y+.25));const a=br.clone().add(V(0,-.25,0)).lerp(hals,k);r[who][1]=Math.min(r[who][1],p.distanceTo(a))}}}for(const w of['daniel','victoria'])r[w]=r[w].map(x=>+x.toFixed(2));E.push(r)}return E};
