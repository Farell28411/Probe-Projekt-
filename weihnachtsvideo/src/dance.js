/* Gruppentanz: 6 Paare, 120 BPM. b = Schläge ab Tanzbeginn. Alles sind reine Funktionen der Zeit. */
import {TAU,ss,lerp,clamp,angLerp,hash,V} from './lib.js';
import {groundY,rampY} from './set.js';
const PI=Math.PI,sin=Math.sin,cos=Math.cos;
export const mix=(a,b,k)=>({x:lerp(a.x,b.x,k),z:lerp(a.z,b.z,k),yaw:angLerp(a.yaw,b.yaw,k)});
const pulse=(b,c,w)=>Math.max(0,1-Math.abs(b-c)/w);
/* --- Formationen --- */
const line=(c,g,b)=>{const q=((b%4)+4)%4,sh=.75*(ss(0,2,q)-ss(2,4,q));const swp=ss(8.2,10.8,b);const off=.45*sin(PI*swp)*(g?1:-1);return{x:(c-2.5)*1.95+(b<0||b>8?0:sh)+off+(g?.32:-.32),z:g?lerp(2.0,-.9,swp):lerp(-.9,2.0,swp),yaw:0}};
const solo=(c,g,b)=>{const r=line(c,g,b);r.yaw+=TAU*ss(4.1,5.9,b)*(g?1:-1)+TAU*ss(12.1,13.9,b)*(g?-1:1);return r};
const ringA=(c,b)=>c/6*TAU+.5+(b-16)*.155;const spinA=b=>(b-16)*TAU/8;
const couple=(c,g,b)=>{const bb=Math.min(b,32.4),a=ringA(c,bb),r=4.75+.25*sin(bb*.7);const cx=sin(a)*r,cz=cos(a)*r;let f=a+PI/2+spinA(bb);const d=.235;const dx=sin(f),dz=cos(f);return g?{x:cx+dx*d,z:cz+dz*d,yaw:f+PI}:{x:cx-dx*d,z:cz-dz*d,yaw:f}};
const turns=(c,g,b)=>{const o=couple(c,g,32),p=couple(c,1-g,32);const cx=(o.x+p.x)/2,cz=(o.z+p.z)/2;const f=ringA(c,32)+PI/2+spinA(32);const op=.235+.20*ss(32,33,b)*(1-ss(39,40,b)),dx=sin(f),dz=cos(f);if(!g)return{x:cx-dx*op,z:cz-dz*op,yaw:f};
  return{x:cx+dx*op,z:cz+dz*op,yaw:f+PI-TAU*ss(33,35,b)-TAU*ss(35,37,b)-TAU*ss(37.2,38.9,b)}};
const wheelR=b=>4.1-2.0*ss(42,44,b)+2.0*ss(45,47,b);const wheelA=(c,g,b)=>(2*c+g)/12*TAU+.4+(b-40)*.20;
const wheel=(c,g,b)=>{const a=wheelA(c,g,b),r=wheelR(b);return{x:sin(a)*r,z:cos(a)*r,yaw:a+PI}};
const vee=(c,g,b)=>{const k=Math.abs(c-2.5);const x=(c-2.5)*1.85,z=2.9-k*.95;const l=ss(50,50.8,b)*(1-ss(53.6,54.4,b));const rot=TAU*ss(50.8,53.6,b);const d=lerp(.42,.20,l);const cz=z-.42;const s=g?1:-1;return{x:x+sin(rot)*d*s,z:cz+cos(rot)*d*s,yaw:rot}};
export function root(i,b){const g=i>=6?1:0,c=i%6;
  if(b<14.4)return solo(c,g,b);if(b<17)return mix(solo(c,g,14.4),couple(c,g,17),ss(14.4,17,b));if(b<32)return couple(c,g,b);if(b<40)return turns(c,g,b);
  if(b<42)return mix(turns(c,g,40),wheel(c,g,42),ss(40,42,b));if(b<47)return wheel(c,g,b);if(b<49.8)return mix(wheel(c,g,47),vee(c,g,49.8),ss(47,49.8,b));return vee(c,g,b)}
/* --- Schrittgenerator: Füße werden aus der Raumbahn geplant und bleiben beim Stehen fest --- */
export function feet(R,s,rate,hw=.095,gy=()=>0,lift=.09){/* R(t), s = Zeit, rate = Schritte je Zeiteinheit */const n=s*rate;const out=[];for(let f=0;f<2;f++){const sd=f?-1:1;const plant=k=>{const r=R((k+.5)/rate);const x=r.x+cos(r.yaw)*hw*sd,z=r.z-sin(r.yaw)*hw*sd;return{x,z,y:gy(x,z),yaw:r.yaw+sd*.12}};
    let k=Math.floor(n);const u=n-k;const sw=((k%2)+2)%2===f;if(sw){const a=plant(k-1),b=plant(k+1);const d=Math.hypot(b.x-a.x,b.z-a.z)+Math.abs(angLerp(0,b.yaw-a.yaw,1))*.12;const e=ss(.04,.96,u);const L=lift*Math.min(1,d/.22);out.push({x:lerp(a.x,b.x,e),z:lerp(a.z,b.z,e),y:lerp(a.y,b.y,ss(.0,.6,u))+L*sin(PI*u),yaw:angLerp(a.yaw,b.yaw,e),pitch:L*(3.2*sin(PI*Math.min(1,u*1.5))*(1-u)-1.2*u*sin(PI*u)),d})}else{const st=plant(k);st.pitch=0;st.d=0;out.push(st)}}return out}
/* --- Armposen im Brustraum: [Lx,Ly,Lz, Rx,Ry,Rz] --- */
const A={rest:[.262,-.535,.05,-.262,-.535,.05],V:[.42,.50,.06,-.42,.50,.06],out:[.66,.03,.10,-.66,.03,.10],front:[.18,-.04,.50,-.18,-.04,.50],hips:[.25,-.35,.09,-.25,-.35,.09],clap:[.03,.02,.38,-.03,.02,.38],round:[.14,.55,.14,-.14,.55,.14],dL:[.38,.50,.08,-.56,-.28,.08],dR:[.56,-.28,.08,-.38,.50,.08],sideL:[.64,.12,.10,-.10,-.02,.34],sideR:[.10,-.02,.34,-.64,.12,.10],cross:[-.10,-.12,.27,.10,-.16,.24],low:[.42,-.40,.14,-.42,-.40,.14],hipUp:[.25,-.35,.09,-.34,.52,.06]};
const E={hips:[.5,.5],hipUp:[.5,0],clap:[.2,.2]};
const SEQ=[[-9,'hips'],[-.6,'hips'],[0,'sideL'],[2,'sideR'],[4,'cross'],[4.9,'round'],[6,'V'],[7,'clap'],[7.5,'out'],[8,'dL'],[9,'dR'],[10,'dL'],[11,'out'],[12,'cross'],[13,'round'],[14,'V'],[15,'front']];
const SEQ2=[[47,'low'],[48,'out'],[49,'front'],[50,'front'],[54.2,'low'],[55,'cross'],[56,'V']];
const key=(seq,b)=>{let i=0;while(i<seq.length-1&&seq[i+1][0]<=b)i++;const p=A[seq[Math.max(0,i-1)][1]],q=A[seq[i][1]],k=ss(0,.62,b-seq[i][0]);const kk=i?k+.10*sin(PI*k)*(1-k):1;return p.map((v,j)=>lerp(v,q[j],kk))};
const mid=(a,b,k)=>a.map((v,i)=>lerp(v,b[i],k));
const locW=(r,x,y,z)=>[r.x+cos(r.yaw)*x+sin(r.yaw)*z,y,r.z-sin(r.yaw)*x+cos(r.yaw)*z];
const FAST=[[4,6],[8.1,10.9],[12,17.2],[33,39],[40,42.2],[47,49.9]];const feetMix=(R,b)=>{let w=0;for(const [a,e] of FAST)w=Math.max(w,ss(a-.4,a+.1,b)*(1-ss(e-.1,e+.5,b)));if(w<=0)return feet(R,b,1);const q=feet(R,b,2,.095,()=>0,.075);if(w>=1)return q;const o=feet(R,b,1);return o.map((f,i)=>({x:lerp(f.x,q[i].x,w),y:lerp(f.y,q[i].y,w),z:lerp(f.z,q[i].z,w),yaw:angLerp(f.yaw,q[i].yaw,w),pitch:lerp(f.pitch||0,q[i].pitch||0,w)}))};
export function dancer(i,b,t){const g=i>=6?1:0,c=i%6;const R=q=>root(i,q);const r=R(b),d=.12,r1=R(b-d);const beatS=.5;const vx=(r.x-r1.x)/d/beatS,vz=(r.z-r1.z)/d/beatS;const spin=clamp((angLerp(0,r.yaw-r1.yaw,1))/d/beatS,-12,12);
  const ft=feetMix(R,b);const p={x:r.x,z:r.z,y:0,yaw:r.yaw,vx,vz,spin,fL:ft[0],fR:ft[1],t};
  const on=ss(-.3,.4,b)*(1-ss(55.6,56,b)),bt=PI*b;const hold=ss(15.6,17,b)*(1-ss(40,40.6,b));const free=on*(1-hold);
  p.hx=(.045*free+.015*hold)*sin(bt);p.hy=-.022*on*(.5+.5*cos(2*bt))-.012-(Math.hypot(vx,vz)>.6?.022:0);const roll=.13*free*sin(bt);p.pel=[.14*free*sin(bt*.5),.02,-roll];p.ch=[-.16*free*sin(bt*.5),.0,roll*.55+.03*hold*sin(bt*.5)];p.hd=[0,-.02,-roll*.2];
  let arm=b<20?key(SEQ,b):key(SEQ2,b);if(g===0&&b<8)arm=[-arm[3],arm[4],arm[5],-arm[0],arm[1],arm[2]];const can=b>=54.2?0:0;p.eL=p.eR=.15;if(b<0){p.eL=p.eR=.5}
  const loc=a=>[[a[0],a[1],a[2]],[a[3],a[4],a[5]]];let [hL,hR]=loc(arm);
  // Kicks
  const kick=(b0,f)=>{const k=pulse(b,b0,.62);if(k<=0)return;const s=ss(0,1,k),F=f?p.fR:p.fL,sd=f?-1:1;const w=locW(r,sd*.10,0,.62);F.x=lerp(F.x,w[0],s);F.z=lerp(F.z,w[2],s);F.y=lerp(F.y,.50,s);F.pitch=lerp(F.pitch||0,.55,s);p.ch[1]-=.10*s;p.hz=-.05*s};
  if(b>8&&b<12){kick(11.5,g)}if(b>6&&b<8)kick(6.5,1-g);
  const q=root(g?c:c+6,b);
  if(hold>0){// Paarhaltung / Unterarmdrehung
    const m=g?q:r,l=g?r:q;const under=ss(32.3,33,b)*(1-ss(39.2,40,b));const cx=(m.x+l.x)/2,cz=(m.z+l.z)/2;const jm=locW({x:cx,z:cz,yaw:m.yaw},.60,1.46+.03*sin(bt*.5),.0);const top=[lerp(m.x,l.x,.78),2.02,lerp(m.z,l.z,.78)];const J=mid(jm,top,under);
    const back=locW(l,.10,1.23,-.135),sho=locW(m,-.225,1.44,-.02);const lowA=[-.50,-.15,.18],lowL=[.52,.02,.12];
    if(!g){hL={w:J,l:hL,k:hold};hR={w:mid(back,locW(m,lowA[0],1.42+lowA[1],lowA[2]),under),l:hR,k:hold};p.eL=.4;p.hd=[.5*hold*(1-under),0,0];p.pR=0}else{hR={w:J,l:hR,k:hold};hL={w:mid(sho,locW(l,lowL[0],1.35+lowL[1],lowL[2]),under),l:hL,k:hold};p.eR=.3;p.hd=[.55*hold*(1-under),-.10*hold,.10*hold*(1-under)];p.ch[1]-=.10*hold*(1-under)}}
  const wh=ss(40.4,42,b)*(1-ss(47,47.8,b));if(wh>0){const n=2*c+g,a=wheelA(c,g,Math.max(42,Math.min(47,b))),R2=wheelR(b);const h=1.02+.95*ss(42.3,44,b)*(1-ss(45,46.6,b))+.12*sin(PI*b+n*TAU/12*2)*(b<42.5||b>46?1:0);const pt=s=>{const aa=a+s*TAU/24;return[sin(aa)*(R2-.04),h,cos(aa)*(R2-.04)]};hL={w:pt(-1),l:Array.isArray(hL)?hL:hL.l,k:wh};hR={w:pt(1),l:Array.isArray(hR)?hR:hR.l,k:wh};p.ch[1]=-.12*ss(42.3,44,b)*(1-ss(45,46.6,b))*1;p.hd[1]-=.25*ss(42.3,44,b)*(1-ss(45,46.6,b))}
  // Hebung
  const lf=ss(50.1,51.0,b)*(1-ss(53.5,54.3,b));if(b>49.4&&b<54.8){const grip=ss(49.5,50.1,b)*(1-ss(54.3,54.8,b));if(!g){p.hy-=.16*ss(49.6,50.1,b)*(1-ss(50.1,50.7,b));const yy=1.02+.62*lf;hL={w:locW(q,.155,yy,-.02),l:hL,k:grip};hR={w:locW(q,-.155,yy,-.02),l:hR,k:grip};p.hd[1]-=.35*lf;p.ch[1]-=.12*lf}else{p.y=.62*lf;p.hy-=.14*ss(49.6,50.1,b)*(1-ss(50.1,50.7,b));const u=lf;const l1=locW(r,.09,.62*lf-.02,-.06),l2=locW(r,-.10,.62*lf+.30,-.36);const put=(F,w,pi)=>{F.x=lerp(F.x,w[0],u);F.y=lerp(F.y,w[1],u);F.z=lerp(F.z,w[2],u);F.pitch=lerp(F.pitch||0,pi,u)};put(p.fL,l1,.9);put(p.fR,l2,1.3);const a=mid(arm,A.V,ss(50.3,51.2,b)*(1-ss(53.6,54.4,b)));[hL,hR]=loc(a);p.ch[1]-=.16*lf;p.hd[1]-=.2*lf}}
  // Schlusspose
  const fin=ss(55.3,56,b);if(fin>0){const br=.012*sin(t*3.2+c);if(g){[hL,hR]=loc(mid(arm,c%2?A.hipUp:[A.hipUp[3]*-1,A.hipUp[4],A.hipUp[5],-A.hipUp[0],A.hipUp[1],A.hipUp[2]],fin));p.eL=c%2?.5:.1;p.eR=c%2?.1:.5;p.pel[2]=(c%2?-1:1)*.13*fin;p.hx=(c%2?.05:-.05)*fin;p.ch[2]=(c%2?1:-1)*.08*fin;p.ch[1]=-.10*fin+br;p.hd=[0,-.08,0]}
    else{const s=c%2?1:-1;p.hipY=lerp(.90,.56,fin);p.hz=-.03*fin;const F=s>0?[p.fL,p.fR]:[p.fR,p.fL];const f1=locW(r,s*.12,0,.34),f2=locW(r,-s*.13,.0,-.42);F[0].x=lerp(F[0].x,f1[0],fin);F[0].z=lerp(F[0].z,f1[2],fin);F[1].x=lerp(F[1].x,f2[0],fin);F[1].z=lerp(F[1].z,f2[2],fin);F[1].y=lerp(F[1].y,.0,fin);F[1].pitch=1.25*fin;const o=[.62,.22,.18,-.62,.22,.18];[hL,hR]=loc(mid(arm,o,fin));p.ch[1]=-.06*fin+br;p.hd=[0,-.12*fin,0]}}
  p.hL=hL;p.hR=hR;p.face={smile:.85,open:.22+.12*sin(b*.9+i),wide:.6,blink:blink(t,i),brow:.5};return p}
export const blink=(t,s)=>{const P=2.6+1.7*hash(s*3.3),u=((t+hash(s)*P)%P);return u<.16?sin(PI*u/.16):0};
/* --- Spalier der Tänzer beim Einzug --- */
const LANE=i=>{const c=i%6,g=i>=6?1:0,s=c<3?-1:1,k=c%3;return{x:s*(3.95+.12*k),z:-7.4+k*1.75+g*.88,yaw:-s*(PI/2-.55)}};
export function lane(i,t,st){const r=LANE(i);const g=i>=6?1:0;const s=hash(i*2.2);const B=st.beat;const ft=[1,-1].map(q=>({x:r.x+cos(r.yaw)*.1*q,z:r.z-sin(r.yaw)*.1*q,y:0,yaw:r.yaw+q*.2}));const sw=sin(PI*B+(i%2)*PI)*(st.clap?1:.0)+.35*sin(t*.9+s*20);const p={x:r.x,z:r.z,y:0,yaw:r.yaw,fL:ft[0],fR:ft[1],t,hx:.035*sw,pel:[0,0,-.05*sw],ch:[0,0,.03*sw],vx:0,vz:0,spin:0};
  const u=.5-.5*cos(TAU*B);const cl=st.clap?[.03+.14*u,-.08+.0*u,.36]:null;const hu=ss(0,1,st.up||0);const w=.05*sin(t*6+s*9);let L=cl?cl:(g?[.25,-.35,.09]:[.262,-.535,.05]),Rr=cl?[-cl[0],cl[1],cl[2]]:(g?[-.25,-.35,.09]:[-.262,-.535,.05]);if(hu>0){L=L.map((v,j)=>lerp(v,[.36+w,.50,.10][j],hu));Rr=Rr.map((v,j)=>lerp(v,[-.36+w,.50,.10][j],hu))}p.hL=L;p.hR=Rr;p.eL=p.eR=!cl&&g?.5:.2;
  let hy=0;if(st.look){let d=Math.atan2(st.look[0]-r.x,st.look[2]-r.z)-r.yaw;d=angLerp(0,d,1);hy=clamp(d,-1,1)}p.hd=[hy,0,0];p.ch[0]=hy*.2;p.face={smile:.8,open:.12+.2*hu,wide:.5,blink:blink(t,i),brow:.3};return p}
/* --- Gehen entlang eines Polygonzugs --- */
export function pathFn(pts){const L=[0];for(let i=1;i<pts.length;i++)L.push(L[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));const tot=L[L.length-1];const at=s=>{s=clamp(s,0,tot);let i=0;while(i<pts.length-2&&L[i+1]<s)i++;const u=(s-L[i])/(L[i+1]-L[i]);return[lerp(pts[i][0],pts[i+1][0],u),lerp(pts[i][1],pts[i+1][1],u)]};
  const sm=s=>{let x=0,z=0;for(let k=-3;k<=3;k++){const q=at(clamp(s+k*.16,0,tot));x+=q[0];z+=q[1]}return[x/7,z/7]};return{tot,at:s=>{const a=sm(s),b=sm(Math.min(tot,s+.06)),c=sm(Math.max(0,s-.06));return{x:a[0],z:a[1],yaw:Math.atan2(b[0]-c[0],b[1]-c[1])}}}}
export function walk(R,t,{rate=1.9,hw=.075,swing=.2,hip=.03,ch=[0,0,0],gy=groundY,ry=rampY}={}){const r=R(t),r1=R(t-.06);const vx=(r.x-r1.x)/.06,vz=(r.z-r1.z)/.06,v=Math.hypot(vx,vz),m=clamp(v/.9);const ft=feet(R,t,rate,hw,gy,.07);const n=t*rate*PI;const y=(ry(r.x,r.z)*2+ry(r.x,r.z-.15)+ry(r.x,r.z+.15))/4;const s=sin(n);const st=y>.02&&v>.1;
  return{x:r.x,z:r.z,y,yaw:r.yaw,vx,vz,spin:0,fL:ft[0],fR:ft[1],t,hy:-.028*m-(st?.05:0)+.016*m*Math.abs(cos(n)),hx:-hip*s*m,pel:[.10*cos(n)*m,.03*m,hip*1.8*s*m],ch:[ch[0]-.10*cos(n)*m,ch[1]+.02*m,ch[2]-hip*.8*s*m],hd:[0,0,0],hL:[.265,-.525,.05-swing*cos(n)*m],hR:[-.265,-.525,.05+swing*cos(n)*m]}}
