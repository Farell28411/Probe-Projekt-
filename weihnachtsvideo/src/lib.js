import * as THREE from 'three';
export const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const lerp=(a,b,t)=>a+(b-a)*t;
export const ss=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
export const TAU=Math.PI*2;
export const hash=n=>{const s=Math.sin(n*127.1+311.7)*43758.5453;return s-Math.floor(s)};
export const rng=s=>{let a=s>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}};
export const wob=(t,s)=>Math.sin(t*1.3+s*7.1)*.5+Math.sin(t*2.17+s*3.7)*.3+Math.sin(t*.61+s*11.3)*.4;
export const angLerp=(a,b,t)=>{let d=(b-a)%TAU;if(d>Math.PI)d-=TAU;if(d<-Math.PI)d+=TAU;return a+d*t};
export function tex(w,h,draw,{srgb=true,repeat}={}){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);
  const t=new THREE.CanvasTexture(c);if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;if(repeat){t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(...repeat)}return t}
/* Regelmäßiges Gitter (nu x nv) mit dynamischen Punkten; wrap = in u geschlossen */
export class Grid{
  constructor(nu,nv,mat,{wrap=true,shadow=true}={}){this.nu=nu;this.nv=nv;this.wrap=wrap;const cu=nu+1,n=cu*nv;
    this.p=new Float32Array(n*3);this.n=new Float32Array(n*3);const uv=new Float32Array(n*2),idx=[];
    for(let j=0;j<nv;j++)for(let i=0;i<cu;i++){uv[(j*cu+i)*2]=i/nu;uv[(j*cu+i)*2+1]=j/(nv-1)}
    for(let j=0;j<nv-1;j++)for(let i=0;i<nu;i++){const a=j*cu+i,b=a+1,c=a+cu,d=c+1;idx.push(a,b,c,b,d,c)}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(this.p,3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('normal',new THREE.BufferAttribute(this.n,3).setUsage(THREE.DynamicDrawUsage));g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.setIndex(idx);
    g.boundingSphere=new THREE.Sphere(V(),1.6);this.mesh=new THREE.Mesh(g,mat);this.mesh.castShadow=shadow;this.mesh.receiveShadow=true;this.g=g}
  set(i,j,x,y,z){const k=(j*(this.nu+1)+i)*3;this.p[k]=x;this.p[k+1]=y;this.p[k+2]=z}
  done(flip=1){const {nu,nv,p,n,wrap}=this,cu=nu+1;
    for(let j=0;j<nv;j++)for(let i=0;i<cu;i++){const i0=i>0?i-1:(wrap?nu-1:0),i1=i<nu?i+1:(wrap?1:nu),j0=Math.max(0,j-1),j1=Math.min(nv-1,j+1);
      const a=(j*cu+i0)*3,b=(j*cu+i1)*3,c=(j0*cu+i)*3,d=(j1*cu+i)*3;const ux=p[b]-p[a],uy=p[b+1]-p[a+1],uz=p[b+2]-p[a+2],vx=p[d]-p[c],vy=p[d+1]-p[c+1],vz=p[d+2]-p[c+2];
      let x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx;const l=(Math.hypot(x,y,z)||1)*flip,k=(j*cu+i)*3;n[k]=x/l;n[k+1]=y/l;n[k+2]=z/l}
    this.g.attributes.position.needsUpdate=true;this.g.attributes.normal.needsUpdate=true}
}
export function merge(list){ // einfache Zusammenführung: [{g,m?,c?}]
  let nv=0,ni=0;for(const o of list){nv+=o.g.attributes.position.count;ni+=o.g.index?o.g.index.count:o.g.attributes.position.count}
  const P=new Float32Array(nv*3),N=new Float32Array(nv*3),C=new Float32Array(nv*3),I=new Uint32Array(ni);let v=0,i=0;const a=V(),nm=new THREE.Matrix3(),col=new THREE.Color();
  for(const o of list){const p=o.g.attributes.position,n=o.g.attributes.normal,m=o.m||new THREE.Matrix4();nm.getNormalMatrix(m);col.set(o.c??0xffffff);
    for(let k=0;k<p.count;k++){a.fromBufferAttribute(p,k).applyMatrix4(m).toArray(P,(v+k)*3);a.fromBufferAttribute(n,k).applyMatrix3(nm).normalize().toArray(N,(v+k)*3);col.toArray(C,(v+k)*3)}
    if(o.g.index)for(let k=0;k<o.g.index.count;k++)I[i++]=o.g.index.getX(k)+v;else for(let k=0;k<p.count;k++)I[i++]=k+v;v+=p.count}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(P,3));g.setAttribute('normal',new THREE.BufferAttribute(N,3));g.setAttribute('color',new THREE.BufferAttribute(C,3));g.setIndex(new THREE.BufferAttribute(I,1));return g}
export const M=(x=0,y=0,z=0,rx=0,ry=0,rz=0,sx=1,sy=sx,sz=sx)=>new THREE.Matrix4().compose(V(x,y,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz,'YXZ')),V(sx,sy,sz));
/* Glitzer: funkelnde Pailletten über Zell-Rauschen im Material */
export const glitterU={t:{value:0}};
export function glitter(mat,amount=1,scale=90,skin=null){const sk=new THREE.Color(skin||'#000');mat.onBeforeCompile=s=>{s.uniforms.uT=glitterU.t;
  s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vGl;').replace('#include <begin_vertex>','#include <begin_vertex>\nvGl=uv;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vGl;uniform float uT;float gh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}')
   .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
   {vec2 q=vGl*vec2(${scale.toFixed(1)},${(scale*.8).toFixed(1)});vec2 c=floor(q);vec2 f=fract(q)-.5;float h=gh(c);vec3 vd=normalize(vViewPosition);float mk=${skin?`smoothstep(.02,.10,distance(diffuseColor.rgb,vec3(${sk.r.toFixed(3)},${sk.g.toFixed(3)},${sk.b.toFixed(3)})))`:'1.'};
    float a=h*6.2831+dot(vd,vec3(23.,17.,11.))*4.+uT*(1.5+h*2.);float s=pow(max(0.,cos(a)),24.)*smoothstep(.5,.15,length(f));
    totalEmissiveRadiance+=(diffuseColor.rgb*.8+.25)*s*mk*${(amount*1.7).toFixed(2)};diffuseColor.rgb*=mix(1.,.9+.2*gh(c+7.),mk);}`)};
  mat.customProgramCacheKey=()=>'gl'+amount+'_'+scale+skin;return mat}
