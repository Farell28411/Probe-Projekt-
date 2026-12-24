// Rendert Einzelbilder: node render.cjs <film.bundle.js> <ausgabeordner> <breite> <höhe> <fps> <teil> <anzahl> [von bis]
// Bereits vorhandene Bilder werden übersprungen, ein Abbruch kann also fortgesetzt werden.
const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const [,,bundle,out,w,h,fps,part,parts,from,to]=process.argv;fs.mkdirSync(out,{recursive:true});const br=await chromium.launch();const p=await br.newPage();p.on('pageerror',e=>{console.log('ERR',e.message);process.exit(1)});
await p.setContent('<body></body>');await p.addScriptTag({path:bundle});const dur=await p.evaluate(()=>window.DUR);await p.evaluate(([w,h])=>window.init(w,h),[+w,+h]);const N=Math.round(dur*fps);const a=from?Math.round(from*fps):0,b=to?Math.round(to*fps):N;let n=0;const t0=Date.now();
const block=12;for(let i=a;i<b;i++){if(Math.floor(i/block)%parts!=part)continue;const f=`${out}/${String(i).padStart(5,'0')}.jpg`;if(fs.existsSync(f)&&fs.statSync(f).size>1000)continue;const d=await p.evaluate(([t,q])=>window.grab(t,q),[i/fps,.94]);fs.writeFileSync(f+'.tmp',Buffer.from(d,'base64'));fs.renameSync(f+'.tmp',f);n++}
console.log(`Teil ${part}: ${n} Bilder, ${((Date.now()-t0)/Math.max(1,n)).toFixed(0)} ms/Bild`);await br.close()})();
