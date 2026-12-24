/* Teil 2 – Nicola meldet sich freiwillig; endet auf der Quiz-Tafel. Nutzt Studio, Figuren und Bildausgabe aus film.js */
import * as THREE from 'three';
import * as F from './film.js';import LINES from './timeline2.json';
import {V,TAU,ss,lerp,clamp,angLerp,wob,glitterU} from './lib.js';import {makeNicola} from './cast.js';import {buildScreen,quizCard,SCR} from './screen.js';import {lane,pathFn,walk,blink} from './dance.js';import {JURY} from './set.js';
const {talk,speaking,mixA,locW,spline,seg,J}=F;F.setLines(LINES);const PI=Math.PI,sin=Math.sin,cos=Math.cos;const LN=id=>LINES.find(l=>l.id===id);
const DUR=70;
/* Schnittzeiten */
const C={host:5.35,seat:12.95,walk:18.2,jury:23.2,trio:25.25,nic:29.1,app:40.7,dan:42.75,two:47.2,point:51.1,llambi:53.95,intro:56.7,pan:59.3,fill:65.2};
const LAND=61.6,BURST=61.9;
/* --- Nicolas Platz: erste Reihe --- */
const SEAT={a:-.30,r:10.78};let seat;const radial=r=>[sin(SEAT.a)*r,cos(SEAT.a)*r];
const gy=(x,z)=>Math.hypot(x,z)>10.22?.22:0,ry=(x,z)=>.22*ss(9.95,10.36,Math.hypot(x,z));
const WP=pathFn([[-3.75,11.85],[-3.0,9.6],[-1.7,7.2],[-.2,3.8],[0,1.6]]);const ws=t=>2.72+1.02*(t-C.walk);
const SPOT={nicola:[0,3.4,0],daniel:[-.80,3.30,.34],victoria:[.70,3.42,-.40]};
const side={nicola:0,daniel:-.60,victoria:.66};
const HP={daniel:[-.60,3.4,.30],victoria:[.60,3.4,-.30]};const OUT={daniel:pathFn([[-.6,3.4],[-1.5,5.4],[-3.0,9]]),victoria:pathFn([[.6,3.4],[-.3,5.6],[-1.8,9.2]])};
/* Standort jeder Figur als reine Funktion der Zeit */
/* T bestimmt die Einstellung: Schritte werden nie über einen Schnitt hinweg geplant */
function root(who,t,T=t){
  if(T<C.seat){if(who==='nicola'){const [x,z]=radial(SEAT.r);return{x,z,yaw:seat.yaw}}const d=who==='daniel'?0:.25,s=1.25*Math.max(0,t-11.5-d-.35*(1-Math.exp(-3*Math.max(0,t-11.5-d))));const p=OUT[who].at(s);return{x:p.x,z:p.z,yaw:angLerp(HP[who][2],p.yaw,ss(11.2+d,11.9+d,t))}}
  if(T<C.walk){const go=Math.max(0,t-17.35)*1.05;if(who==='nicola'){const r=lerp(SEAT.r,10.36,ss(14.2,14.9,t))-go;const [x,z]=radial(r);return{x,z,yaw:seat.yaw}}
    const s=who==='daniel'?-1:1;const near=ss(12.4,14.4,t);const r=lerp(7.6,9.42,near)-Math.max(0,t-17.5)*.9;const lat=lerp(.62,.98,near)*s;const [bx,bz]=radial(r);const x=bx+cos(seat.yaw)*lat,z=bz-sin(seat.yaw)*lat;const face=seat.yaw+PI+s*.55*near;return{x,z,yaw:angLerp(face,seat.yaw,ss(17.2,18.1,t))}}
  if(T<C.trio){const p=WP.at(ws(t));const o=side[who];return{x:p.x+cos(p.yaw)*o,z:p.z-sin(p.yaw)*o,yaw:p.yaw}}
  const [x,z,yaw]=SPOT[who];return{x,z,yaw}}
const turnS=t=>ss(59.0,59.8,t); // alle drehen sich zum Bildschirm
const laughs=[[46.6,47.6],[50.6,51.2],[54.6,56.4]];const laugh=t=>laughs.reduce((m,[a,b])=>Math.max(m,ss(a,a+.3,t)*(1-ss(b-.3,b+.2,t))),0);
const base=(who,t)=>{const r=root(who,t);const seatY=who==='nicola'||(t>C.seat&&t<C.walk);const p=walk(q=>root(who,q,t),t,who==='daniel'?{rate:1.9,hw:.10,swing:.12,hip:.012,gy:seatY?gy:()=>0,ry:seatY?ry:()=>0}:{rate:1.95,hw:.07,swing:.12,hip:.03,gy:seatY?gy:()=>0,ry:seatY?ry:()=>0});return p};
/* --- Moderation --- */
function host(f,who,t){const D=who==='daniel',s=D?1:2;const T=talk(who,t),sp=speaking(who,t);const p=base(who,t);const moving=clamp(Math.hypot(p.vx,p.vz)/.6);const w1=wob(t*2.1,s),w2=wob(t*2.6,s+5),lg=laugh(t),e=T.on?T.o:0;
  const other=Math.max(speaking(D?'victoria':'daniel',t),speaking('nicola',t));let look=0,pitch=0;
  if(t<C.host)look=D?-.5:-.75;else if(t<C.seat){const to=D?-.62:-.42;const wh=ss(5.3,5.5,t)*(1-ss(9.0,9.5,t));look=lerp((D?.62:-.62)*(.5+.5*sin(t*.9)),to,Math.max(wh,ss(10.8,11.3,t)*.5));look*=1-moving*.8}
  else if(t<C.walk){look=(D?.12:-.12);pitch=t<14.6?.16:.03}else if(t<C.trio)look=.35*sin(t*.9+s)+(D?.25:-.25);
  else{look=(D?.55:-.50);const cam=D?ss(42.6,43,t)*0:0;const mine=sp*(.35+.35*sin(t*.9+s));look=lerp(look,D?.05:.05,mine);look=lerp(look,D?1.0:.95,D?ss(51.6,52.1,t)*(1-ss(53.7,54,t)):0);look=lerp(look,D?1.1:-1.1,turnS(t));pitch=-.28*turnS(t)}
  const nod=.05*sin(t*3.1+s)*sp+.05*e*sp-.05*lg*sin(t*15);p.hd=[look+.06*wob(t*1.1,s),pitch+nod,.05*wob(t*.8,s+3)+(D?.03:-.05)];p.ch[0]+=look*.28*(1-moving);p.ch[1]+=.008*sin(t*1.9+s)+.05*lg;p.hx+=.02*sin(t*.55+s*2)*(1-moving);
  if(t>C.trio){const y=turnS(t)*(D?1.15:-1.15);p.ch[0]+=y*.45;p.pel[0]+=y*.25}
  const m=clamp(sp);const mic=mixA([.16,-.27,.27],[.055,-.055,.255],m);let free=mixA([.255,-.44,.14],[.30+.05*w1,-.18+.07*w2,.33+.05*w1],m);const G=(a,b,x)=>{free=mixA(free,x,ss(a-.35,a,t)*(1-ss(b,b+.4,t)))};
  if(!D){G(5.4,8.0,[.50,.18,.36]);G(14.7,17.0,[.34,-.12,.42]);G(18.2,25.2,[.24,-.24,.30]);G(26,28.4,[.42,-.10,.34]);G(57.0,63,[.42,.34,.16])}
  else{G(8.9,10.6,[.50,-.02,.34]);G(14.4,17.4,[.16,-.24,.33]);G(18.2,25.2,[.15,-.25,.27]);G(43.2,44.4,[.36,-.06,.36]);G(44.8,46.6,[.25,-.14,.42]);G(47.5,49.0,[.30,-.04,.42]);G(49.4,50.9,[.42,.08,.30]);G(51.5,53.8,[.30,.16,.28]);G(59.2,64,[.52,.30,.10])}
  let mk=mic;if(D){p.hR=[-mk[0],mk[1],mk[2]];p.hL=free;p.pL=lerp(0,-1.2,m*.7)}else{p.hL=mk;p.hR=[-free[0],free[1],free[2]];p.pR=lerp(0,1.2,m*.7);
    const give=ss(28.7,29.3,t)*(1-ss(40.8,41.4,t));if(give>0){const q=N.mouth;p.yaw=p.yaw-.42*give;p.hL={w:[q.x+.19,q.y-.17,q.z+.13],l:mk,k:give};f.give=give}else f.give=0}
  if(moving>.3&&t<C.seat){const k=moving*(1-m);p.hL=Array.isArray(p.hL)?mixA(p.hL,[.27,-.46,.10-.1*sin(t*6)],k*.6):p.hL}
  p.face={smile:lerp(.66,.42,T.on)+.4*lg+(D?0:.12),open:T.on?T.o*.62:lg*.5,wide:T.on?T.w*.9:.3,brow:.35+.8*e*(.5+.5*sin(t*2.3))+(D?.9*ss(43,43.4,t)*(1-ss(44.6,45,t)):0),blink:blink(t,s*4),gx:clamp(look*.3,-.5,.5),gy:0,squint:.5*lg+(D?.35*ss(51.5,52,t)*(1-ss(53.6,54,t)):0)};
  f.micAim=null;f.pose(p);f.head.updateMatrixWorld(true);const mouth=V(0,-.062,.125).applyMatrix4(f.head.matrixWorld);let aim=mouth.lerp(f.C.clone().add(V(0,.30,0)).add(V(sin(p.yaw)*.55,0,cos(p.yaw)*.55)),1-m);if(!D&&f.give>0)aim=aim.lerp(N.mouth.clone(),f.give);f.micAim=aim;if(f.o.tick)f.o.tick(f,p)}
/* --- Nicola --- */
function nicola(f,t){const s=9,T=talk('nicola',t),sp=speaking('nicola',t);const st=ss(14.2,15.1,t);let p=base('nicola',t);const moving=clamp(Math.hypot(p.vx,p.vz)/.6),lg=laugh(t),e=T.on?T.o:0;
  if(t<15.1){const r=root('nicola',t);const ft=[1,-1].map(q=>{const [x,z]=radial(10.36);return{x:x+cos(r.yaw)*.09*q,z:z-sin(r.yaw)*.09*q,y:.22,yaw:r.yaw+q*.1}});p={x:r.x,z:r.z,y:.22,yaw:r.yaw,vx:0,vz:0,spin:0,fL:ft[0],fR:ft[1],t,sit:1-ss(14.25,14.95,t),hipY:lerp(.55,f.hipH,st),hx:0,hy:0,pel:[0,0,0],ch:[0,.42*sin(PI*clamp((t-14.2)/.9)),0],hd:[0,0,0]}}
  const rise=ss(1.15,1.55,t)*(1-ss(6.5,7,t));const jump=rise*Math.abs(sin(t*7.5))*(t<C.seat?1:0);p.hy=(p.hy||0)+.035*jump;p.ch[1]=(p.ch[1]||0)+.06*rise+.008*sin(t*2+s);
  let L=[.262,-.50,.08],R=[-.262,-.50,.08];if(t<15.1){L=mixA([.13,-.36,.33],L,st);R=mixA([-.13,-.36,.33],R,st)}
  const g=(a,b,l,r)=>{const k=ss(a-.35,a,t)*(1-ss(b,b+.4,t));if(l)L=mixA(L,l,k);if(r)R=mixA(R,r,k)};const wv=.07*sin(t*13);
  g(1.5,5.3,[.16,-.30,.34],[-.20+wv,.56,.10]);g(13.0,14.1,[.07,-.10,.20],[-.07,-.12,.19]);g(15.4,17.3,[.05,-.08,.22],[-.05,-.10,.22]);g(18.8,23.4,[.32+wv,.42,.18],null);
  g(25.3,28.9,[.06,-.30,.24],[-.05,-.31,.25]);g(29.5,30.4,[.34+wv,.24,.24],null);g(30.9,33.6,[.30,-.16,.34],[-.08,-.10,.20]);g(34.3,36.9,[.42,.06+.03*wob(t*2,3),.30],[-.40,.04,.30]);g(37.5,40.4,[.05,-.08,.18],[-.05,-.10,.18]);g(40.8,42.6,[.06,-.30,.24],[-.05,-.31,.25]);g(43.6,46.8,[.24,-.34,.10],[-.24,-.34,.10]);g(47.4,50.8,[.10,-.26,.27],[-.10,-.27,.27]);g(51.2,53.6,[.05,-.20,.25],[-.05,-.21,.25]);g(57.2,58.8,[.05,.02,.27],[-.05,.02,.27]);g(59.6,64,[.05,.05,.24],[-.05,.04,.24]);
  let look=0,pitch=0;if(t<C.seat)look=.18*sin(t*2.3)*(1-rise)+.1;else if(t<C.walk){look=t<15?.35*sin(t*2.1):.30*sin(t*1.6);pitch=t<14.6?-.18:0}else if(t<C.trio)look=.55*sin(t*1.25);else{const v=speaking('victoria',t),d=speaking('daniel',t);look=.10*sin(t*.8);look=lerp(look,.62,v);look=lerp(look,-.70,d*(t<51.2?1:.4));look=lerp(look,.95,ss(52.2,52.7,t)*(1-ss(56.4,56.9,t)));look=lerp(look,.22+.25*sin(t*1.1),sp);look=lerp(look,1.15,turnS(t));pitch=-.30*turnS(t)}
  p.hd=[look,pitch+.05*e*sp+.04*sin(t*3)*sp-.05*lg*sin(t*15)+(t>48.6&&t<50.4?.12*Math.max(0,sin((t-48.6)*TAU*1.1)):0),.07*wob(t*.9,s)];p.ch[0]=(p.ch[0]||0)+look*.22*(1-moving);if(t>C.trio){p.hx=(p.hx||0)+.022*sin(t*.8);p.hy+=.016*Math.abs(sin(t*6.3))*ss(37.4,37.8,t)*(1-ss(40.2,40.6,t));p.ch[0]+=.45*turnS(t);p.pel[0]+=.3*turnS(t)}
  p.hL=L;p.hR=R;p.eL=p.eR=.18+.35*ss(43.6,44,t)*(1-ss(46.8,47.2,t));
  if(t>=C.walk&&t<C.trio){const d=F.H.daniel;const h=d.el[0].clone().lerp(d.wr[0],.22);p.hR={w:[h.x,h.y+.05,h.z],l:R,k:1}}
  p.face={smile:lerp(.85,.55,T.on)+.25*lg,open:T.on?T.o*.62:(.10*rise+.45*lg+.35*ss(61.8,62.1,t)),wide:T.on?T.w*.9:.5,brow:.5+.8*rise+.5*e+1.0*turnS(t),blink:blink(t,s),gx:clamp(look*.3,-.5,.5),gy:0,squint:.4*lg};f.pose(p);f.head.updateMatrixWorld(true);f.mouth=V(0,-.062,.125).applyMatrix4(f.head.matrixWorld)}
/* --- Jury reagiert --- */
const juryTweak=(id,t)=>(p,f)=>{const s={jorge:3,motsi:5,llambi:7}[id];const r={x:JURY.seatX,z:J.find(j=>j.id===id).z,yaw:-PI/2};const nic=t<C.walk?.72:t<C.trio?.55:.34;p.hd=[nic+.06*wob(t,s),.02,.05*wob(t*.8,s+1)];const clap=(t>14.8&&t<25.2)||(t>40.4&&t<42.9);const B=.5-.5*cos(t*TAU*(1.9+.1*s));
  if(id!=='llambi'){p.face.smile=1;if(clap){p.hL=[.03+.13*B,-.06,.36];p.hR=[-.03-.13*B,-.06,.36];p.face.open=.3}if(id==='motsi'&&t>23&&t<25.3){p.hL=[.40+.05*sin(t*10),.42,.14];p.hR=[-.40+.05*sin(t*10),.42,.14];p.face.open=.55;p.ch[2]+=.08*sin(t*8)}if(t>54.6&&t<56.8){p.hd[0]=(id==='jorge'?.75:.7);p.face.open=.3+.2*sin(t*14);p.ch[1]+=.05}}
  else{p.hd=[nic*.8,.05,0];if(clap){const b=.5-.5*cos(t*TAU*1.1);p.hL=[.03+.08*b,-.12,.33];p.hR=[-.03-.08*b,-.12,.33]}
    const a=ss(54.1,54.4,t)*(1-ss(56.6,57,t));if(a>0){const poi=ss(55.0,55.25,t);p.hd=[lerp(nic*.8,.10,a),.06+.03*poi,.04*a];const eyes=locW(r,-.27,f.C.y+.20,.20),you=locW(r,-.22,f.C.y+.02,.50);const w=mixA(eyes,you,poi);p.hR={w,l:[-.2,-.3,.3],k:a};p.face.angry=.55;p.face.squint=.75;p.face.brow=-.5;const sm=ss(55.7,56,t);p.face.smile+=.75*sm;p.face.angry-=.35*sm;p.face.brow+=1.4*sm}}};
/* --- Kamera --- */
const SP=radial(10.7);const FIT=[0,SCR.y,SCR.z+.07+SCR.h/2/Math.tan(17.5*PI/180)];
let SHOTS;const mkShots=()=>[[0,spl([[0,[.6,2.0,4.6],[-1.2,1.35,10.5],34],[1.5,[-.6,1.75,5.2],[-2.6,1.2,10.5],33],[3.4,[-1.7,1.55,6.6],[SP[0]+.05,1.22,SP[1]],27],[5.35,[-1.9,1.5,7.0],[SP[0],1.24,SP[1]],24]])],
 [C.host,seg([.1,1.55,7.6],[0,1.52,7.2],[0,1.36,3.4],[-.05,1.36,3.4],31)],[C.seat,seg([SP[0]*.44+.25,1.72,SP[1]*.44],[SP[0]*.50-.10,1.62,SP[1]*.50],[SP[0],1.10,SP[1]],[SP[0],1.22,SP[1]],36,33)],
 [C.walk,t=>{const q=WP.at(ws(t)),u=(t-C.walk)/5;return{p:[q.x+lerp(1.3,.5,u),lerp(1.35,1.5,u),q.z-lerp(3.9,3.4,u)],l:[q.x,1.18,q.z],f:38}}],
 [C.jury,seg([5.2,1.7,-.5],[5.5,1.66,-.4],[9.9,1.30,-.85],[9.9,1.31,-.8],31,30)],
 [C.trio,seg([.25,1.55,7.7],[.05,1.52,7.1],[0,1.32,3.4],[0,1.34,3.4],32)],[C.nic,seg([-.35,1.5,6.0],[-.22,1.48,5.55],[.10,1.40,3.4],[.08,1.42,3.4],25,24)],[C.app,seg([0,1.6,7.7],[.1,1.6,8.0],[0,1.36,3.3],[0,1.38,3.3],33)],
 [C.dan,seg([.55,1.58,5.75],[.45,1.56,5.55],[-.50,1.48,3.4],[-.50,1.48,3.4],27)],[C.two,seg([-.25,1.55,6.0],[-.35,1.53,5.75],[-.36,1.42,3.4],[-.36,1.42,3.4],28)],[C.point,seg([.35,1.55,5.8],[.25,1.55,5.6],[-.46,1.50,3.4],[-.46,1.50,3.4],27)],
 [C.llambi,seg([6.3,1.62,1.35],[6.6,1.56,1.5],[9.9,1.34,1.75],[9.9,1.36,1.82],27,25)],[C.intro,t=>fitEnd(t,spl([[C.intro,[-.1,1.55,7.7],[0,1.34,3.4],32],[C.pan,[0,1.6,7.5],[0,1.42,3.3],32],[61.2,[.1,2.7,6.0],[0,2.9,-2.5],38],[62.6,[.05,3.4,3.6],[0,3.65,SCR.z],36],[64.4,[0,SCR.y,SCR.z+8.2],[0,SCR.y,SCR.z],35]])(Math.min(t,64.4)))]];
/* sanft auf bildfüllend einschwenken, danach exakt stillstehen */
function fitEnd(t,c){const u=ss(62.8,C.fill-.1,t);return u<=0?c:{p:mixA(c.p,FIT,u),l:mixA(c.l,[0,SCR.y,SCR.z],u),f:lerp(c.f,35,u)}}
function spl(K){return t=>spline(K,t)}
const LT=[[31.6,36.6,'Nicola aus Weimar','DIE FREIWILLIGE  ·  GRÖSSTER FAN IM SAAL']];
function crowdState(t){const c={clap:0,cheer:0,beat:t*3.4,sync:false,vol:0,look:null,t0:-9};const ap=(a,b,cl,ch)=>{const k=ss(a,a+.5,t)*(1-ss(b-.7,b,t));if(k>.02){c.clap=cl*k;c.cheer=ch*k}};c.vol=1-ss(1.6,2.2,t);const n=N;if(t>1.9)c.look=[n.P.x,1,n.P.z];ap(5.3,8.1,.75,.10);ap(14.6,25.4,.85,.2);ap(33.6,34.5,.4,.1);ap(40.3,42.9,.95,.35);ap(59.2,66,.8,.3);if(t>C.llambi&&t<C.intro)c.look=[9.9,1,1.8];if(t>60)c.look=[0,3.5,-8.5];return c}
let N=null,scr=null;
async function init2(w,h){await F.init(w,h);let best=null;for(const p of F.crowd.people)if(p.row===0&&(!best||Math.abs(p.a-SEAT.a)<Math.abs(best.a-SEAT.a)))best=p;best.hide=true;SEAT.a=best.a;SEAT.r=10.78;const [x,z]=radial(10.78);seat={x,z,yaw:Math.atan2(-x,-z)};[SP[0],SP[1]]=radial(10.7);SHOTS=mkShots();N=makeNicola();F.scene.add(N.root);scr=buildScreen(F.scene);F.D.forEach(f=>f.root.visible=true)}
function draw(t){const {S,L,cam,crowd,H,JU,D}=F;const c=F.pick(SHOTS,DUR,t);F.setCam(c,t);glitterU.t.value=t;S.update(t,0);S.confetti(t-BURST);S.snow.uniforms.h.value=F.H0;S.snow.uniforms.k.value=c.f<33?.75:1;
  const down=(()=>{const u=clamp((t-57.6)/(LAND-57.6));return ss(0,1,u)})();scr.update(t,down,clamp((t-BURST)/1.5));
  nicolaFirst(t);const cs=crowdState(t);D.forEach((f,k)=>f.pose(lane(k,t,{clap:cs.clap>.1,beat:t*1.7+k*.13,look:t>60?[0,3,-9]:[N.P.x,1,N.P.z]})));J.forEach(j=>F.jury(JU[j.id],j,t+300,juryTweak(j.id,t)));
  const aud=t<C.host||t>=C.seat&&t<C.jury,jy=t>=C.jury&&t<C.trio||t>=C.llambi&&t<C.intro;L.key.intensity=290;L.key.position.set(2.5,9.4,12.5);L.key.target.position.set(0,0,1.5);L.key.angle=.74;if(aud){L.key.position.set(1.5,8.8,.5);L.key.target.position.set(SP[0]*.8,0,SP[1]*.8);L.key.intensity=230}if(t>=C.walk&&t<C.jury){L.key.position.set(.5,8.8,-4.5);L.key.target.position.set(-1,0,6);L.key.intensity=lerp(340,190,(t-C.walk)/5)}if(jy){L.key.position.set(0,8.5,3.5);L.key.target.position.set(9.8,0,0);L.key.intensity=250}
  L.rim.intensity=190;L.rim.target.position.set(0,0,2.5);L.mid.intensity=aud?52:26;L.wash.color.setHSL(.93,.9,.6);L.wash.intensity=30;L.wash.target.position.set(1,0,0);const party=ss(59,60,t);S.beams.forEach((m,k)=>{const sp=lerp(.35,.9,party);m.rotation.set(.45*sin(t*sp+k*1.3)-.2*cos(k),0,.5*cos(t*sp*.8+k*2.1));m.material.uniforms.c.value.setHSL([.10,.60,.95][k%3],.8,.62);m.material.uniforms.k.value=aud?.12:.22*(1-ss(62.5,64,t)*.8)});
  crowd.update(cam,t,cs);F.present(c,t,false,1,window.VERBUND?1:ss(0,.7,t));const q=ss(C.fill,C.fill+.5,t);if(q>0){card.width=F.W0;card.height=F.H0;const kc=card.getContext('2d');quizCard(kc,F.W0,F.H0,t,1);if(window.VERBUND&&t>66.15){card2.width=F.W0;card2.height=F.H0;quizCard(card2.getContext('2d'),F.W0,F.H0,t-20*TAU/18/.10,1);kc.globalAlpha=ss(66.2,66.9,t);kc.drawImage(card2,0,0);kc.globalAlpha=1}F.ctx.save();F.ctx.globalAlpha=q;F.ctx.drawImage(card,0,0);F.ctx.restore()}F.lowerThirds(t,LT)}
const card=document.createElement('canvas'),card2=document.createElement('canvas');
function nicolaFirst(t){const {H}=F;/* Nicola braucht Daniels Arm, Victoria braucht Nicolas Mund */host(H.daniel,'daniel',t);nicola(N,t);host(H.victoria,'victoria',t)}
window.probe=t=>{nicolaFirst(t);return[['nicola',N],['daniel',F.H.daniel],['victoria',F.H.victoria]].map(([n,f])=>[n,...[f.head.position,f.wr[0],f.wr[1],f.an[0],f.an[1],f.hipj[0]].map(v=>[v.x,v.y,v.z])])};
let R0=0;window.init=init2;window.draw=draw;window.schild=F.schildTest(draw);window.DUR=DUR;window.shot=async(w,h,t,q=.92)=>{if(!R0){await init2(w,h);R0=1}draw(t);return F.out.toDataURL('image/jpeg',q)};
window.grab=async(t,q)=>{draw(t);const b=await new Promise(z=>F.out.toBlob(z,'image/jpeg',q));const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode.apply(null,a.subarray(i,i+32768));return btoa(s)};
