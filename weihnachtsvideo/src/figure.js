/* Prozedurale Trickfigur: Skelett per IK, Körper/Glieder/Kleid als dynamische Gitter, Kopf mit Mimik. +z = Blickrichtung, +x = linke Körperseite */
import * as THREE from 'three';
import {V,clamp,lerp,ss,TAU,tex,Grid,merge,M,glitter,hash} from './lib.js';
const std=o=>new THREE.MeshStandardMaterial(o);
const q0=new THREE.Quaternion(),q1=new THREE.Quaternion(),q2=new THREE.Quaternion(),e0=new THREE.Euler(),t0=V(),t1=V(),t2=V(),t3=V(),t4=V(),m0=new THREE.Matrix4();
const samp=(arr,t)=>{const f=clamp(t)*(arr.length-1),i=Math.min(arr.length-2,Math.floor(f)),k=f-i,s=k*k*(3-2*k);return lerp(arr[i],arr[i+1],lerp(k,s,.5))};
/* ---------- Kopfform ---------- */
export function headShape(o){const W=o.w??.083,H=.125,D=.1,jaw=o.jaw??.34,nose=o.nose??1;
  const wj=y=>{const t=clamp(-y);return 1-jaw*Math.pow(t,1.7)+.05*Math.exp(-((y+.12)**2)/.05)};
  const zoff=(x,y)=>{const g=(cx,cy,sx,sy)=>Math.exp(-((x-cx)**2)/(2*sx*sx)-((y-cy)**2)/(2*sy*sy));
    return nose*(.024*g(0,-.022,.0095,.013)+.011*g(0,.006,.0075,.02)+.006*(g(.011,-.026,.006,.006)+g(-.011,-.026,.006,.006)))-.013*(g(.031,.013,.015,.012)+g(-.031,.013,.015,.012))+.004*(g(.031,.036,.02,.007)+g(-.031,.036,.02,.007))+.005*g(0,-.1,.018,.012)+.004*(g(.045,-.025,.018,.018)+g(-.045,-.025,.018,.018))+.004*g(0,-.06,.02,.014)};
  const pt=(d,out)=>{const w=W*wj(d.y);out.set(d.x*w,d.y*H,d.z*D*(d.z>0?.92:1.04)*(1-.12*Math.pow(clamp(-d.y),2)));if(d.z>0)out.z+=zoff(out.x,out.y)*ss(0,.35,d.z);return out};
  const z=(x,y)=>{const dy=clamp(y/H,-.99,.99),dx=clamp(x/(W*wj(dy)),-.99,.99),r=1-dy*dy-0;const c=Math.sqrt(Math.max(0.0001,r));const sx=clamp(dx/ c*c,-c,c);const dz=Math.sqrt(Math.max(0,r-sx*sx));return dz*D*.92*(1-.12*Math.pow(clamp(-dy),2))+zoff(x,y)*ss(0,.35,dz)};
  return{W,H,D,pt,z}}
function sph(nu,nv,fn){const g=new THREE.SphereGeometry(1,nu,nv),p=g.attributes.position,d=V(),o=V();for(let i=0;i<p.count;i++){d.fromBufferAttribute(p,i).normalize();fn(d,o);p.setXYZ(i,o.x,o.y,o.z)}g.computeVertexNormals();
  // Naht glätten
  const n=g.attributes.normal;for(let j=0;j<=nv;j++){const a=j*(nu+1),b=a+nu;t0.fromBufferAttribute(n,a).add(t1.fromBufferAttribute(n,b)).normalize();n.setXYZ(a,t0.x,t0.y,t0.z);n.setXYZ(b,t0.x,t0.y,t0.z)}return g}
const HAIR={
  short:(d,a)=>{const k=ss(.52,.66,d.y+ss(.25,-.5,d.z)*1.05-.05*d.x*d.x);return[k,.010+.016*ss(.3,.9,d.y)*ss(-.6,.6,d.z)+.0022*Math.sin(d.x*46+d.z*9)]},
  side:(d,a)=>{const k=ss(.50,.64,d.y+ss(.3,-.45,d.z)*1.1+.10*d.x);return[k,.010+.024*ss(.35,.85,d.y)*ss(-.5,.7,d.z)*(1+.45*Math.sin(d.x*3+1))+.0022*Math.sin(d.x*38+d.y*22+d.z*6)]},
  slick:(d,a)=>{const k=ss(.62,.74,d.y+ss(.3,-.5,d.z)*1.12+.16*Math.abs(d.x)-.06*Math.cos(d.x*7));return[k,.009+.0022*Math.sin(d.x*60)]},
  bun:(d,a)=>{const k=ss(.56,.68,d.y+ss(.35,-.4,d.z)*1.35);return[k,.011+.0018*Math.sin(Math.atan2(d.x,d.y)*34)]},
  long:(d,a)=>{const part=Math.exp(-(((d.x-.18)/.05)**2))*ss(-.2,.4,d.z)*.007;const k=ss(.56,.70,d.y+ss(.42,-.25,d.z)*1.6+.32*Math.abs(d.x-.12));return[k,0.012+.011*ss(.45,1,d.y)-part+.0012*Math.sin(Math.atan2(d.x-.18,d.y+.5)*42)]},
  curls:(d,a)=>{const k=ss(.52,.68,d.y+ss(.45,-.3,d.z)*1.7+.3*Math.abs(d.x));return[k,.04]}};
/* Gesichtsfarben (Rouge, Lidschatten, Bartschatten) als Textur auf der Kopfkugel: vorne u=.25 */
function faceTex(o){return tex(1024,512,(c,w,h)=>{c.fillStyle=o.skin;c.fillRect(0,0,w,h);const at=(x,y)=>[w*(.25+Math.asin(clamp(x,-1,1))/TAU),h*(1-(Math.asin(clamp(y,-1,1))/Math.PI+.5))];
  const blob=(x,y,rx,ry,col,al)=>{const [px,py]=at(x,y);c.save();c.translate(px,py);c.scale(rx,ry);const g=c.createRadialGradient(0,0,0,0,0,1);const k=new THREE.Color(col);const q=`${k.r*255|0},${k.g*255|0},${k.b*255|0}`;const m=k.clone().convertLinearToSRGB();const z=`${m.r*255|0},${m.g*255|0},${m.b*255|0}`;g.addColorStop(0,`rgba(${z},${al})`);g.addColorStop(1,`rgba(${z},0)`);c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore()};
  for(const s of[1,-1]){blob(s*.52,-.22,62,42,o.blush||'#e0604f',o.sex==='f'?.42:.22);if(o.shadow)blob(s*.38,.16,44,30,o.shadow,.75)}blob(0,-.2,30,30,'#e0604f',.16);
  if(o.beard){const k=new THREE.Color(o.beard).convertLinearToSRGB();const z=`${k.r*255|0},${k.g*255|0},${k.b*255|0}`;for(let i=0;i<9000;i++){const u=hash(i),v=hash(i+.37),x=(u*2-1),y=-.15-v*.8;const side=ss(.55,.9,Math.abs(x));const lim=lerp(-.36,.02,side)-.05*Math.cos(x*9);if(y>lim)continue;const [px,py]=[w*(.25+x*.27),h*(1-(Math.asin(y)/Math.PI+.5))];const mouth=Math.exp(-((x/.30)**4)-(((y+.485)/.075)**4));if(mouth>.4)continue;c.fillStyle=`rgba(${z},${(o.beardA??.4)*ss(lim,lim-.12,y)})`;c.beginPath();c.arc(px,py,3.2,0,TAU);c.fill()}}})}
function buildHead(o,seg){const S=headShape(o),grp=new THREE.Group(),k=o.headScale??1.12;const skin=o.skinMat;const faceMat=std({map:faceTex(o),roughness:.5});
  const g=sph(seg*2,seg*2,(d,out)=>S.pt(d,out));const head=new THREE.Mesh(g,faceMat);head.castShadow=true;grp.add(head);
  for(const s of[1,-1]){const ear=new THREE.Mesh(new THREE.SphereGeometry(1,12,10),skin);ear.scale.set(.011,.027,.018);ear.position.set(s*S.W*1.0,-.004,-.006);ear.rotation.y=s*.35;grp.add(ear);
    if(o.earring){const r=new THREE.Mesh(new THREE.SphereGeometry(.0085,10,8),std({color:o.earring,metalness:.9,roughness:.2,emissive:o.earring,emissiveIntensity:.25}));r.position.set(s*S.W*1.05,-.038,0);r.scale.y=1.9;grp.add(r)}}
  // Augen
  const ex=.031,ey=.013,er=.0212*(o.eye??1);const eyeTex=tex(256,128,(c,w,h)=>{c.fillStyle='#f6f3ef';c.fillRect(0,0,w,h);const x=w*.25,y=h*.5;const r=(q,col)=>{c.fillStyle=col;c.beginPath();c.ellipse(x,y,q,q,0,0,TAU);c.fill()};r(25,'#1a120e');r(22,o.iris||'#5a3a20');const gr=c.createRadialGradient(x,y+6,4,x,y,22);gr.addColorStop(0,'#ffffff66');gr.addColorStop(1,'#00000000');c.fillStyle=gr;c.beginPath();c.arc(x,y,22,0,TAU);c.fill();r(11,'#050505');c.fillStyle='#fff';c.beginPath();c.arc(x-8,y-9,5,0,TAU);c.fill()});
  const eyes=[];const lidMat=std({color:o.lid||o.skin,roughness:.6,side:THREE.DoubleSide});const lash=std({color:0x0c0808,roughness:.8});
  for(const s of[1,-1]){const e=new THREE.Group();const zz=S.z(s*ex,ey)-er*.50;e.position.set(s*ex,ey,zz);const ball=new THREE.Mesh(new THREE.SphereGeometry(er,24,16),std({map:eyeTex,roughness:.12,emissive:0xffffff,emissiveMap:eyeTex,emissiveIntensity:.12}));
    const br=new THREE.Group();br.rotation.y=0;ball.rotation.y=0;br.add(ball);e.add(br);
    const up=new THREE.Group();const lid=new THREE.Mesh(new THREE.SphereGeometry(er*1.09,20,10,0,TAU,0,Math.PI*.5),lidMat);up.add(lid);
    const la=new THREE.Mesh(new THREE.TorusGeometry(er*1.1,er*(o.lash??.07),6,20,Math.PI),lash);la.rotation.x=Math.PI/2;up.add(la);e.add(up);
    const lo=new THREE.Group();const l2=new THREE.Mesh(new THREE.SphereGeometry(er*1.07,20,10,0,TAU,Math.PI*.5,Math.PI*.5),lidMat);lo.add(l2);e.add(lo);
    const brow=new Grid(6,9,std({color:o.brow||o.hairCol,roughness:.9,side:THREE.DoubleSide}),{shadow:false});grp.add(brow.mesh);grp.add(e);eyes.push({s,e,br,up,lo,brow})}
  // Mund
  const N=20;const lips=new Grid(N*2,4,std({color:o.lips||0xb5655a,roughness:.38}),{shadow:false});const inn=new Grid(N,3,std({color:0x3a0d10,roughness:.9}),{wrap:false,shadow:false});const teeth=new Grid(N,3,std({color:0xfbf8f2,roughness:.25,emissive:0xffffff,emissiveIntensity:.1}),{wrap:false,shadow:false});grp.add(lips.mesh,inn.mesh,teeth.mesh);
  [lips,inn,teeth].forEach(x=>x.mesh.material.side=THREE.DoubleSide);
  // Haare
  const hs=o.hair;const hm=std({color:o.hairCol,roughness:o.hairRough??.55,side:THREE.DoubleSide,map:hairTex()});
  if(hs&&HAIR[hs]){const f=HAIR[hs];const hg=sph(seg*3,seg*2,(d,out)=>{S.pt(d,out);if(d.z>0&&Math.abs(d.y)<.6)out.z=Math.sqrt(Math.max(0,1-d.x*d.x-d.y*d.y))*S.D*.92;const [kk,th]=f(d,Math.atan2(d.x,d.z));const h=lerp(-.04,th,ss(0,.55,kk));t4.copy(d);t4.y*=.9;out.addScaledVector(t4,h)});const hm1=new THREE.Mesh(hg,hm);hm1.castShadow=true;grp.add(hm1)}
  if(hs==='curls'){const L=[],b=new THREE.SphereGeometry(1,9,7);const dd=V(),oo=V();const n=210;for(let i=0;i<n;i++){const y=1-2*(i+.5)/n,r=Math.sqrt(1-y*y),a=i*2.39996;dd.set(Math.cos(a)*r,y,Math.sin(a)*r);const [kk]=HAIR.curls(dd);if(kk<.55)continue;S.pt(dd,oo);oo.addScaledVector(dd,.038+.022*hash(i));const q=.022+.009*hash(i+5);L.push({g:b,m:M(oo.x,oo.y,oo.z,i,i*2,i*3,q,q*1.12,q*.9)})}const c=new THREE.Mesh(merge(L),std({color:o.hairCol,roughness:.62}));c.castShadow=true;grp.add(c)}
  if(hs==='bun'){const b=new THREE.Mesh(sph(24,18,(d,out)=>out.copy(d).multiplyScalar(.042+.002*Math.sin(Math.atan2(d.y,d.x)*3+d.z*14))),hm);b.position.set(0,.035,-.128);b.castShadow=true;grp.add(b);if(o.bow){const c=std({color:o.bow,roughness:.4,emissive:o.bow,emissiveIntensity:.1});for(const s of[1,-1]){const w=new THREE.Mesh(new THREE.SphereGeometry(1,14,10),c);w.scale.set(.036,.022,.01);w.position.set(s*.034,.075,-.115);w.rotation.z=s*.45;grp.add(w)}}}
  if(o.acc)o.acc(grp,S);
  grp.scale.setScalar(k);
  const hv=V();
  grp.face=f=>{const sm=f.smile??.5,op=clamp(f.open??0),wd=f.wide??0;
    for(const {s,e,br,up,lo,brow} of eyes){br.rotation.set(-(f.gy||0)*.5,(f.gx||0)*.6,0);const bl=clamp(f.blink||0);const base=o.lidOpen??.62;up.rotation.x=lerp(-base+ .12*sm,.42,bl)+(f.squint||0)*.35;lo.rotation.x=lerp(.62-.22*sm,.32,bl)-(f.squint||0)*.2;
      const L=.0215,by=.041+(f.brow||0)*.009;const an=(f.angry||0)+(o.browAng||0);for(let j=0;j<9;j++){const u=j/8,x=s*(.0125+u*L*1.75),y=by+Math.sin(u*2.5)*(.0055)*(o.browArch??1)-an*(1-u)*.010+an*u*.003;const th=(o.browTh??.0036)*(1-.55*u)*(j===0?.7:1);for(let i=0;i<=6;i++){const a=i/6*TAU;const yy=y+Math.sin(a)*th;brow.set(i,j,x+Math.cos(a)*th*.2,yy,S.z(x,yy)+.0022+Math.cos(a)*.0030)}}brow.done()}
    const my=-.0605,hw=.0245*(1+.34*sm+.22*wd-.14*op),cor=.0125*sm-.001;const up=.0015+op*.0045,dn=.0015+op*.021*(1-.25*wd);const lt=.0052*(o.lipTh??1),lb=.0066*(o.lipTh??1);
    const mid=u=>my+cor*(u*u)-.003*sm*(1-u*u);const env=u=>Math.pow(Math.max(0,1-u*u),.62);
    for(let i=0;i<=N*2;i++){const top=i<=N,u=top?-1+2*i/N:1-2*(i-N)/N;const x=u*hw,m=mid(u),ev=env(u);const cup=top?(.0012*Math.cos(u*7)*(1-Math.abs(u))):0;
      const yi=top?m+up*ev:m-dn*ev,yo=top?yi+lt*(ev*.9+.1)+cup:yi-lb*(ev*.95+.05);
      for(let j=0;j<4;j++){const k=j/3,y=lerp(yi,yo,k),xx=x*(1+.05*k);lips.set(i,j,xx,y,S.z(xx,y)+.0006+Math.sin(k*Math.PI)*.0034*(.35+.65*ev)-(j===3?.0014:0)-(j===0?.002*op:0))}}
    for(let i=0;i<=N;i++){const u=-1+2*i/N,x=u*hw*.99,m=mid(u),ev=env(u);for(let j=0;j<3;j++){const y=lerp(m-dn*ev,m+up*ev,j/2);inn.set(i,j,x,y,S.z(x,y)-.0012);const yt=lerp(m+up*ev-Math.min(.0078,(up+dn)*.8)*ev,m+up*ev,j/2);teeth.set(i,j,x*.93,yt,S.z(x*.93,yt)-.0004)}}
    lips.done();inn.done();teeth.done()};
  grp.shape=S;return grp}
let _ht;function hairTex(){return _ht||(_ht=tex(256,64,(c,w,h)=>{for(let x=0;x<w;x++){const v=178+77*hash(x*1.7);c.fillStyle=`rgb(${v},${v},${v})`;c.fillRect(x,0,1,h)}},{repeat:[2,1]}))}
/* ---------- Hand ---------- */
let HG;function handGeo(){if(HG)return HG;const cap=(r,l)=>new THREE.CapsuleGeometry(r,l,3,8);const L=[{g:new THREE.SphereGeometry(1,14,10),m:M(0,-.045,0,0,0,0,.019,.047,.036)}];
  [-.026,-.009,.009,.025].forEach((z,i)=>{const l=[.03,.037,.035,.026][i];L.push({g:cap(.0088,l),m:M(-.003,-.092-l*.25,z,0,0,-.16)},{g:cap(.0078,l*.7),m:M(-.013,-.120-l*.62,z,0,0,-.42)})});
  L.push({g:cap(.0095,.036),m:M(-.012,-.052,.040,-.62,0,-.25)});return HG=merge(L)}
const shoeM=[merge([{g:new THREE.SphereGeometry(1,16,10),m:M(0,-.045,.055,0,0,0,.046,.04,.128)},{g:new THREE.SphereGeometry(1,12,8),m:M(0,-.02,-.025,0,0,0,.043,.055,.05)},{g:new THREE.BoxGeometry(.075,.018,.21),m:M(0,-.078,.045)}])];
const shoeF=merge([{g:new THREE.SphereGeometry(1,14,10),m:M(0,-.085,.105,.12,0,0,.034,.02,.058)},{g:new THREE.SphereGeometry(1,14,10),m:M(0,-.047,.04,.62,0,0,.026,.022,.082)},{g:new THREE.SphereGeometry(1,12,8),m:M(0,-.018,-.02,0,0,0,.028,.035,.032)},{g:new THREE.CylinderGeometry(.011,.006,.085,8),m:M(0,-.062,-.034,.08)}]);
/* ---------- Kleidungstexturen: u=.5 vorne, v=0 Hüfte … 1 Halsansatz ---------- */
export function suitTex(o){return tex(512,512,(c,w,h)=>{c.fillStyle=o.jacket;c.fillRect(0,0,w,h);const cx=w/2,Y=v=>h*(1-v);
  const vb=o.vbot??.34;c.fillStyle=o.shirt||'#fbfaf7';c.beginPath();c.moveTo(cx-54,Y(1));c.lineTo(cx,Y(vb));c.lineTo(cx+54,Y(1));c.fill();
  if(o.tie){c.fillStyle=o.tie;c.beginPath();c.moveTo(cx-9,Y(.9));c.lineTo(cx+9,Y(.9));c.lineTo(cx+13,Y(vb+.1));c.lineTo(cx,Y(vb));c.lineTo(cx-13,Y(vb+.1));c.fill()}
  else for(let i=0;i<4;i++){c.fillStyle='#22222a';c.beginPath();c.arc(cx,Y(.8-i*.1),2.6,0,TAU);c.fill()}
  for(const s of[1,-1]){c.fillStyle=o.lapel;c.beginPath();c.moveTo(cx+s*50,Y(1));c.lineTo(cx,Y(vb-.01));c.lineTo(cx+s*30,Y(.55));c.lineTo(cx+s*66,Y(.72));c.lineTo(cx+s*58,Y(.76));c.lineTo(cx+s*76,Y(1));c.fill();c.strokeStyle='#0005';c.lineWidth=2;c.stroke()}
  c.strokeStyle='#0007';c.lineWidth=2.5;c.beginPath();c.moveTo(cx,Y(vb));c.lineTo(cx+5,Y(0));c.stroke();c.fillStyle=o.button||'#111';c.beginPath();c.arc(cx+7,Y(vb-.06),4,0,TAU);c.fill();
  if(o.waist){c.fillStyle=o.waist;c.fillRect(0,Y(.33),w,h);c.fillStyle=o.band||'#d8b45a';c.fillRect(0,Y(.345),w,7)}
  if(o.pocket){c.fillStyle=o.pocket;c.beginPath();c.moveTo(cx+88,Y(.7));c.lineTo(cx+100,Y(.755));c.lineTo(cx+108,Y(.71));c.lineTo(cx+118,Y(.75));c.lineTo(cx+120,Y(.7));c.fill()}
  if(o.deco)o.deco(c,w,h,Y)})}
export function gownTex(o){return tex(512,512,(c,w,h)=>{const Y=v=>h*(1-v);c.fillStyle=o.skin;c.fillRect(0,0,w,h);c.fillStyle=o.col;const top=o.top??.78,dip=o.dip??.1,bk=o.back??.3;c.beginPath();c.moveTo(0,h);for(let x=0;x<=w;x+=4){const u=x/w,f=Math.exp(-(((u-.5)/.075)**2)),b=Math.exp(-((Math.min(u,1-u)/.13)**2));c.lineTo(x,Y(top+.02*Math.cos((u-.5)*TAU*2)-dip*f-bk*b))}c.lineTo(w,h);c.fill();
  if(o.straps){c.lineWidth=16;c.strokeStyle=o.col;for(const s of[1,-1]){c.beginPath();c.moveTo(w/2+s*62,Y(top-.02));c.lineTo(w/2+s*70,Y(1));c.stroke();c.beginPath();c.moveTo(w/2+s*(w/2-52),Y(top-.2));c.lineTo(w/2+s*(w/2-70),Y(1));c.stroke()}}
  if(o.deco)o.deco(c,w,h,Y)})}
const PROF={m:{w:[.150,.160,.147,.150,.170,.186,.190,.150,.070],d:[.112,.115,.108,.112,.124,.128,.112,.082,.058]},f:{w:[.146,.158,.128,.108,.130,.146,.150,.118,.050],d:[.105,.112,.092,.082,.098,.112,.092,.066,.044]}};
export class Figure{
  constructor(o){this.o=o;const f=this.f=o.sex==='f';this.root=new THREE.Group();const H=this.H=o.height??(f?1.70:1.80);const k=this.k=H/1.78;const seg=o.seg??20;
    o.skin=o.skin||'#e8b796';this.skinMat=o.skinMat=std({color:o.skin,roughness:.52});
    this.thigh=.445*k;this.shin=.44*k;this.ank=f?.115:.09;this.hipH=(this.thigh+this.shin)*.985+this.ank;this.ua=.285*k;this.fa=.255*k;this.spine=.50*k;
    const bodyMat=o.bodyTex?std({map:o.bodyTex,roughness:o.bodyRough??.7,metalness:o.bodyMetal??0}):std({color:o.col,roughness:.6});if(o.glit)glitter(bodyMat,o.glit,o.glitS??70,o.skin);
    this.torso=new Grid(36,22,bodyMat);this.add(this.torso);
    const sleeve=o.sleeve?std({color:o.sleeve,roughness:o.bodyRough??.7}):this.skinMat;if(o.sleeve&&o.sleeveGlit)glitter(sleeve,o.sleeveGlit,40);
    const leg=o.leg?std({color:o.leg,roughness:.75}):this.skinMat;
    this.arm=[0,1].map(()=>{const g=new Grid(12,18,sleeve);this.add(g);return g});this.legs=[0,1].map(()=>{const g=new Grid(14,20,leg);this.add(g);return g});
    this.neck=new Grid(16,6,this.skinMat);this.add(this.neck);
    const hm=o.glove?std({color:o.glove,roughness:.5}):this.skinMat;this.hand=[0,1].map(i=>{const m=new THREE.Mesh(handGeo(),hm);m.castShadow=true;m.matrixAutoUpdate=false;this.root.add(m);return m});
    if(o.cuff)this.cuffs=[0,1].map(()=>{const m=new THREE.Mesh(new THREE.CylinderGeometry(.033,.034,.03,14),std({color:o.cuff,roughness:.7}));m.matrixAutoUpdate=false;this.root.add(m);return m});
    const sm=std({color:o.shoe??0x111114,roughness:.22,metalness:o.shoeMetal??0});this.shoe=[0,1].map(()=>{const m=new THREE.Mesh(f||o.heels?shoeF:shoeM[0],sm);m.castShadow=true;m.matrixAutoUpdate=false;this.root.add(m);return m});if(o.heels&&!f)this.ank=.115;
    if(o.skirt){const s=o.skirt;const mt=std({color:s.col,roughness:s.rough??.55,side:THREE.DoubleSide,map:s.tex||null});if(s.glit)glitter(mt,s.glit,s.gs??110);this.skirt=new Grid(s.nu??72,s.nv??16,mt);this.add(this.skirt)}
    this.head=buildHead(o,seg);this.root.add(this.head);
    if(o.bowtie){const b=std({color:o.bowtie,roughness:.4});this.bow=new THREE.Group();for(const s of[1,-1]){const w=new THREE.Mesh(new THREE.ConeGeometry(.024,.05,12),b);w.rotation.z=s*Math.PI/2;w.position.x=s*.024;w.scale.z=.5;this.bow.add(w)}const c=new THREE.Mesh(new THREE.SphereGeometry(.011,10,8),b);this.bow.add(c);this.root.add(this.bow)}
    if(o.long){this.locks=new Grid(48,16,std({color:o.hairCol,roughness:.5,side:THREE.DoubleSide,map:hairTex()}),{wrap:false});this.add(this.locks)}
    if(o.collar){this.collar=new Grid(28,4,std({color:o.collar,roughness:.7,side:THREE.DoubleSide}));this.add(this.collar)}
    if(o.extra)o.extra(this);
    this.C=V();this.P=V();this.N=V();this.qp=new THREE.Quaternion();this.qc=new THREE.Quaternion();this.qh=new THREE.Quaternion();this.sh=[V(),V()];this.el=[V(),V()];this.wr=[V(),V()];this.kn=[V(),V()];this.an=[V(),V()];this.hipj=[V(),V()];this.prev=null}
  add(g){this.root.add(g.mesh);(this.grids||(this.grids=[])).push(g)}
  limb(grid,A,B,C,prof,ref,flat=1){const nu=grid.nu,nv=grid.nv;const ab=t0.copy(B).sub(A),bc=t1.copy(C).sub(B);const L1=ab.length(),L2=bc.length();ab.divideScalar(L1||1);bc.divideScalar(L2||1);
    const n=t2.crossVectors(ab,bc);if(n.length()<.06){n.lerp(ref,.9)}n.normalize();const kk=.32*Math.min(L1,L2),tot=L1+L2;const a0=ab.clone(),b0=bc.clone(),nn=n.clone();const c=V(),tn=V(),bn=V();
    for(let j=0;j<nv;j++){const s=j/(nv-1)*tot;if(s<L1-kk){c.copy(A).addScaledVector(a0,s);tn.copy(a0)}else if(s>L1+kk){c.copy(B).addScaledVector(b0,s-L1);tn.copy(b0)}else{const q=(s-L1+kk)/(2*kk);const u=1-q;c.set(0,0,0).addScaledVector(B,1).addScaledVector(a0,-kk*u*u).addScaledVector(b0,kk*q*q);tn.copy(a0).multiplyScalar(u).addScaledVector(b0,q).normalize()}
      bn.crossVectors(tn,nn).normalize();const r=samp(prof,j/(nv-1));for(let i=0;i<=nu;i++){const a=i/nu*TAU,x=Math.cos(a)*r*flat,y=Math.sin(a)*r;grid.set(i,j,c.x+nn.x*x+bn.x*y,c.y+nn.y*x+bn.y*y,c.z+nn.z*x+bn.z*y)}}
    grid.done(1)}
  ik(A,T,l1,l2,pole,outMid,outEnd){const d=t0.copy(T).sub(A);let L=d.length();const mx=(l1+l2)*.997,mn=Math.abs(l1-l2)+.05;const Lc=clamp(L,mn,mx);d.divideScalar(L||1);outEnd.copy(A).addScaledVector(d,Lc);const a=(l1*l1+Lc*Lc-l2*l2)/(2*Lc),h=Math.sqrt(Math.max(0,l1*l1-a*a));
    const p=t1.copy(pole).addScaledVector(d,-pole.dot(d));if(p.lengthSq()<1e-6)p.set(0,0,1);p.normalize();outMid.copy(A).addScaledVector(d,a).addScaledVector(p,h)}
  /* p: {x,y,z,yaw, hx,hy,hz, pel:[yaw,pitch,roll], ch:[..], hd:[..], fL,fR:{x,y,z,yaw,pitch}(Welt), hL,hR:[x,y,z](Brustraum, Ursprung Schultermitte) oder {w:[x,y,z]}, eL,eR: Ellbogen-Schwenk, pL,pR: Handdrehung, face} */
  pose(p){const f=this.f,k=this.k;const yaw=p.yaw||0;const cy=Math.cos(yaw),sy=Math.sin(yaw);const P=this.P;const gx=p.hx||0,gz=p.hz||0;P.set(p.x+cy*gx+sy*gz,(p.y||0)+(p.hipY??this.hipH)+(p.hy||0),p.z-sy*gx+cy*gz);
    const E=(a,y0)=>{e0.set(a?.[1]||0,y0+(a?.[0]||0),a?.[2]||0,'YXZ');return e0};
    this.qp.setFromEuler(E(p.pel,yaw));this.qc.setFromEuler(E(p.ch,yaw));this.qh.setFromEuler(E(p.hd,yaw));
    const up=V(0,1,0),upp=up.clone().applyQuaternion(this.qp),upc=up.clone().applyQuaternion(this.qc);
    const W=P.clone().addScaledVector(upp,this.spine*.36);const C=this.C.copy(W).addScaledVector(upc,this.spine*.56);const N=this.N.copy(C).addScaledVector(upc,.055*k);
    // Beine
    for(const g of this.grids)g.g.boundingSphere.center.set(P.x,P.y,P.z);
    const fwd=V(0,0,1).applyQuaternion(this.qp);
    for(let i=0;i<2;i++){const s=i?-1:1,ft=i?p.fR:p.fL;const hj=this.hipj[i].set(s*(f?.082:.092)*k,-.03,0).applyQuaternion(this.qp).add(P);const fy=ft.yaw??yaw,pi=ft.pitch||0;const T=V(ft.x,ft.y+this.ank,ft.z);
      if(pi){const L=.13;T.y+=Math.sin(pi)*L;T.x+=Math.sin(fy)*(1-Math.cos(pi))*L;T.z+=Math.cos(fy)*(1-Math.cos(pi))*L}
      const pole=V(Math.sin(fy),0,Math.cos(fy)).multiplyScalar(.6).add(fwd).addScaledVector(V(cy,0,-sy),s*.12);if(ft.knee)pole.addScaledVector(V(cy,0,-sy),s*ft.knee);this.ik(hj,T,this.thigh,this.shin,pole,this.kn[i],this.an[i]);
      const lp=this.o.leg?(this.o.legProf||[.070,.090,.083,.070,.063,.060,.058,.060]):[.080,.084,.074,.056,.050,.051,.040,.030,.030];this.limb(this.legs[i],hj,this.kn[i],this.an[i],lp.map(x=>x*k),V(cy,0,-sy));
      q0.setFromEuler(e0.set(pi,fy,0,'YXZ'));this.shoe[i].matrix.compose(this.an[i],q0,t0.set(k,k,k));}
    // Rumpf
    const pr=PROF[f?'f':'m'],g=this.torso,nv=g.nv,nu=g.nu;const bw=this.o.build??1;const c=V(),bust=f?(this.o.bust??1):0,bel=this.o.belly??0;
    const base=P.clone().addScaledVector(upp,-.085*k);const jac=this.o.jacketFlare??0;
    for(let j=0;j<nv;j++){const t=j/(nv-1);// Bezier base-W-N
      const b=t<.5?0:0;const u=1-t;c.set(0,0,0).addScaledVector(base,u*u*u).addScaledVector(W,3*u*u*t*.75+3*u*t*t*.25).addScaledVector(P,3*u*u*t*.25).addScaledVector(C,3*u*t*t*.75).addScaledVector(N,t*t*t);
      q0.copy(this.qp).slerp(this.qc,ss(.15,.7,t));let w=samp(pr.w,t)*k*bw,d=samp(pr.d,t)*k*lerp(1,bw,.6);if(f&&this.o.skirt){const q=lerp(.80,1,ss(.20,.36,t));w*=q;d*=q}if(jac){w+=jac*.03*ss(.25,0,t);d+=jac*.03*ss(.25,0,t)}
      for(let i=0;i<=nu;i++){const a=i/nu*TAU;const sx=-Math.sin(a),cz=-Math.cos(a);// u=.5 vorne
        const e=.86;const X=Math.sign(sx)*Math.pow(Math.abs(sx),e)*w;let Z=Math.sign(cz)*Math.pow(Math.abs(cz),e)*d;if(bust&&cz>0){const bx=X/(.062*k),by=(t-.63)/.085;Z+=.036*bust*k*(Math.exp(-((bx-1)**2)*1.3-by*by)+Math.exp(-((bx+1)**2)*1.3-by*by))}if(bel&&cz>0)Z+=bel*.05*Math.exp(-(((t-.28)/.17)**2))*cz;if(cz<0&&t<.22)Z-=.02*k*ss(.22,.05,t)*-cz;
        t3.set(X,0,Z).applyQuaternion(q0);g.set(i,j,c.x+t3.x,c.y+t3.y,c.z+t3.z)}}
    g.done(1);
    // Arme
    for(let i=0;i<2;i++){const s=i?-1:1,h=(i?p.hR:p.hL)||[s*.262,-.535,.05];const sw=(f?.150:.183)*k*lerp(1,bw,.7);const S=this.sh[i];const T=V();
      const isW=!Array.isArray(h);if(isW){T.fromArray(h.w);if(h.l){t4.set(h.l[0]*k,h.l[1]*k,h.l[2]*k).applyQuaternion(this.qc).add(C);T.lerp(t4,1-h.k)}}else T.set(h[0]*k,h[1]*k,h[2]*k).applyQuaternion(this.qc).add(C);
      t0.copy(T).sub(C);const rise=clamp(t0.dot(upc)/(.5*k));S.set(s*(sw-.03*rise),-.028*k+.05*k*Math.max(0,rise),0).applyQuaternion(this.qc).add(C);
      const es=(i?p.eR:p.eL)||0;const pole=V(s*(.42+es),-.75+.55*es,-.85).applyQuaternion(this.qc);this.ik(S,T,this.ua,this.fa,pole,this.el[i],this.wr[i]);
      const ap=this.o.sleeve?(this.o.sleeveProf||[.024,.058,.063,.057,.053,.050,.047,.045,.043,.040,.037]):(f?[.018,.044,.046,.040,.036,.034,.034,.033,.029,.025,.023]:[.020,.054,.056,.048,.044,.041,.041,.038,.033,.029,.027]);
      const A2=S.clone().addScaledVector(t0.set(-s,-.12,0).applyQuaternion(this.qc),.062*k);this.limb(this.arm[i],A2,this.el[i],this.wr[i],ap.map(x=>x*k),t2.set(0,0,1).applyQuaternion(this.qc).clone());
      // Hand: -y entlang Unterarm, Handfläche -x*s
      const dir=t0.copy(this.wr[i]).sub(this.el[i]).normalize().clone();const y=dir.clone().negate();const palmRef=V(-s,0,.25).applyQuaternion(this.qc);const ph=(i?p.pR:p.pL)||0;let x=palmRef.negate().addScaledVector(y,-palmRef.dot(y)).normalize();const z=V().crossVectors(x,y).normalize();
      m0.makeBasis(x,y,z);q1.setFromRotationMatrix(m0);if(ph){q2.setFromAxisAngle(y,ph);q1.premultiply(q2)}const hb=(i?p.bR:p.bL)||0;if(hb){q2.setFromAxisAngle(z,hb);q1.premultiply(q2)}
      const hs=(f?.92:1.06)*k;this.hand[i].matrix.compose(this.wr[i],q1,t3.set(hs,hs,hs*1));if(this.cuffs)this.cuffs[i].matrix.compose(t3.copy(this.wr[i]).addScaledVector(dir,-.004),q1,t4.set(1,1,1))}
    // Hals + Kopf
    const hb=N.clone().addScaledVector(upc,.055*k);const hq=this.qh;const hc=hb.clone().add(t3.set(0,.113*(this.o.headScale??1.12),.026).applyQuaternion(hq));
    const ng=this.neck;for(let j=0;j<6;j++){const t=j/5;c.copy(N).addScaledVector(upc,-.03).lerp(t3.copy(hc).addScaledVector(t4.set(0,1,-.25).applyQuaternion(hq),-.065),t);q0.copy(this.qc).slerp(hq,t);const r=(f?lerp(.052,.041,ss(0,.6,t)):lerp(.068,.054,ss(0,.6,t)))*k*lerp(1,bw,.4);for(let i=0;i<=16;i++){const a=i/16*TAU;t3.set(-Math.sin(a)*r,0,-Math.cos(a)*r).applyQuaternion(q0);ng.set(i,j,c.x+t3.x,c.y+t3.y,c.z+t3.z)}}ng.done(1);
    this.head.position.copy(hc);this.head.quaternion.copy(hq);this.head.face(p.face||{});
    if(this.collar){const g=this.collar;for(let j=0;j<4;j++){const t=j/3;c.copy(N).addScaledVector(upc,-.02+.062*t);for(let i=0;i<=g.nu;i++){const a=i/g.nu*TAU,fr=Math.max(0,-Math.cos(a));const r=(lerp(.084,.066,t)+.004*fr)*k;t3.set(-Math.sin(a)*r,-.030*t*fr*fr,-Math.cos(a)*r+.004).applyQuaternion(this.qc);g.set(i,j,c.x+t3.x,c.y+t3.y,c.z+t3.z)}}g.done(1)}
    if(this.bow){this.bow.position.copy(N).add(t3.set(0,.020,.088*k).applyQuaternion(this.qc));this.bow.quaternion.copy(this.qc)}
    if(this.skirt)this.doSkirt(p,upp);if(this.locks)this.doLocks(p,hc,hq);if(this.o.tick)this.o.tick(this,p)}
  doSkirt(p,upp){const s=this.o.skirt,g=this.skirt,k=this.k,nu=g.nu,nv=g.nv;const om=p.spin||0,fl=(s.flare??.2)+Math.min(s.maxFlare??.42,Math.abs(om)*(s.spinF??.055));const lift=Math.min(.3,Math.abs(om)*.022);const L=s.len*k;
    const lx=-(p.vx||0)*.055,lz=-(p.vz||0)*.055;const st=this.P.clone().addScaledVector(upp,(s.top??.10)*k);const w0=(s.w0??.128)*k,d0=(s.d0??.098)*k;const pts=[];for(let i=0;i<2;i++)pts.push([this.hipj[i],this.kn[i]],[this.kn[i],this.an[i]]);
    const right=V(1,0,0).applyQuaternion(this.qp),fw=V(0,0,1).applyQuaternion(this.qp);const nf=s.folds??11,fa=s.foldA??.11;const c=V(),dv=V();
    for(let j=0;j<nv;j++){const t=j/(nv-1);const y=t*L*(1-lift*t);c.copy(st);c.y-=y*lerp(upp.y,1,t);c.x-=upp.x*y*(1-t);c.z-=upp.z*y*(1-t);c.x+=lx*t*t;c.z+=lz*t*t;
      const hipB=ss(0,.22,t);const tw=-om*.05*t*t;const cs=pts.map(([a,b])=>{const u=clamp((a.y-c.y)/((a.y-b.y)||1e-4));return[lerp(a.x,b.x,u),lerp(a.z,b.z,u),Math.abs(lerp(a.y,b.y,u)-c.y)]});
      for(let i=0;i<=nu;i++){const a=i/nu*TAU;dv.set(0,0,0).addScaledVector(right,-Math.sin(a+tw)).addScaledVector(fw,-Math.cos(a+tw));dv.y=0;dv.normalize();
        let w=lerp(w0,.168*k,hipB),d=lerp(d0,.135*k,hipB);const sn=Math.sin(a),cn=Math.cos(a);let r=1/Math.sqrt((sn/w)**2+(cn/d)**2);r+=fl*L*Math.pow(t,s.pow??1.25);
        for(const q of cs)if(q[2]<.1){const dx=q[0]-c.x,dz=q[1]-c.z;const pr=dx*dv.x+dz*dv.z,pp=Math.abs(-dx*dv.z+dz*dv.x);if(pp<.16){const need=pr+(s.pad??.095)*k*Math.sqrt(1-(pp/.16)**2)+.012;if(need>r)r=lerp(r,need,.96*ss(0,.4,t))}}
        r+=fa*Math.pow(t,1.4)*(.4+fl)*L*(Math.sin(a*nf+(p.x+p.z)*1.2)*.5+Math.sin(a*(nf*2-1)+1.3)*.22);t3.copy(dv).multiplyScalar(Math.max(.03,r));const wave=s.hem?s.hem(a,t):0;g.set(i,j,c.x+t3.x,Math.max(c.y+wave*t,(p.y||0)+.012),c.z+t3.z)}}
    if(p.sit>0)this.lap(p,st,right,p.sit);g.done(1)}
  /* Rock im Sitzen: Schlauch entlang der Oberschenkel, der über die Knie fällt */
  lap(p,st,right,k){const g=this.skirt,H=this.hipj[0].clone().lerp(this.hipj[1],.5),K=this.kn[0].clone().lerp(this.kn[1],.5),A=this.an[0].clone().lerp(this.an[1],.5);const kn=Math.hypot(this.kn[0].x-this.kn[1].x,this.kn[0].z-this.kn[1].z)/2;const T1=K.clone().sub(H).normalize(),T2=A.clone().sub(K).normalize(),up=V(),T=V(),c=V(),e=V();const n=g.nv-1;
    for(let j=0;j<=n;j++){const t=j/n,b=ss(.42,.78,t);if(t<.12)c.copy(st).lerp(H,t/.12);else if(t<.62)c.copy(H).lerp(K,(t-.12)/.5);else c.copy(K).addScaledVector(T2,(t-.62)/.38*.30);T.copy(T1).lerp(T2,b).normalize();if(t<.12)T.lerp(V(0,-1,0),1-t/.12).normalize();up.crossVectors(T,right).normalize();
      const w=lerp(.135,kn+.092,ss(0,.35,t))+.012*b,d=lerp(.105,.098,ss(0,.3,t))+.012*b;
      for(let i=0;i<=g.nu;i++){const a=i/g.nu*TAU,f=1+.05*ss(.6,1,t)*Math.sin(a*9);const cs=-Math.cos(a);e.copy(c).addScaledVector(right,-Math.sin(a)*w*f).addScaledVector(up,cs*d*f);const q=((g.nu+1)*j+i)*3,P=g.p;g.set(i,j,lerp(P[q],e.x,k),lerp(P[q+1],e.y,k),lerp(P[q+2],e.z,k))}}}
  doLocks(p,hc,hq){const g=this.locks,l=this.o.long,hs=this.o.headScale??1.12;const om=p.spin||0;const c=V();const S=this.head.shape;q0.copy(hq);
    for(let i=0;i<=g.nu;i++){const u=i/g.nu,a=lerp(-l.span,l.span,u);const rr=1+.02*Math.sin(u*40);t3.set(Math.sin(a)*S.W*1.13*rr,.035*Math.cos(a*.9),-Math.cos(a)*S.D*1.12*rr).multiplyScalar(hs).applyQuaternion(hq);const top=c.copy(hc).add(t3).clone();
      const out=V(Math.sin(a),0,-Math.cos(a)).applyQuaternion(this.qc);const len=l.len*(1-.12*Math.abs(Math.sin(u*9)))*(1-.12*Math.pow(Math.abs(a/l.span),4));
      for(let j=0;j<g.nv;j++){const t=j/(g.nv-1);const y=t*len;const wv=(l.wave??.012)*Math.sin(t*l.wn+u*7)*ss(.1,.5,t);// Schulter/Rücken-Abstand
        const over=ss(.10,.2,y);const push=over*(.045+.03*Math.abs(Math.sin(a)))+wv+t*t*Math.min(.16,Math.abs(om)*.012);
        const x=top.x+out.x*push-(p.vx||0)*.035*t*t-om*.012*t*out.z,z=top.z+out.z*push-(p.vz||0)*.035*t*t+om*.012*t*out.x;g.set(i,j,x,top.y-y,z)}}
    g.done(1)}
}
