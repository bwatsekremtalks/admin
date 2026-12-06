// usage: [ANIM=anim|anim2|anim3] [SUB=8] node render.js <outDir> [workers=4] [fromFrame=0] [toFrame=1740]
//   ANIM = dossier de l'animation à rendre (anim = modèle 1, anim2 = modèle 2 « Éditorial », anim3 = modèle 3 « Pop »)
// 4 sub-samples per output frame (1/240 s apart = 180° shutter) -> blended later by ffmpeg (motion blur)
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const FPS=30,SUB=+(process.env.SUB||4),SUBDT=1/(60*SUB),DUR=58,N=FPS*DUR,CH=15;   // SUB samples spread over 1/60 s (180° shutter)
const out=process.argv[2],WK=+(process.argv[3]||4),from=+(process.argv[4]||0),to=+(process.argv[5]||N);
fs.mkdirSync(out,{recursive:true});
const chunks=[];for(let a=from;a<to;a+=CH)chunks.push([a,Math.min(to,a+CH)]);
let done=0;const t0=Date.now(),total=to-from;
async function worker(w){
 const b=await chromium.launch({args:['--disable-checker-imaging']});
 const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 p.on('pageerror',e=>console.log('PAGEERR',e.message));
 await p.goto('file://'+__dirname+'/'+(process.env.ANIM||'anim')+'/index.html',{waitUntil:'load'});await p.evaluate(()=>window.ready);
 const cdp=await p.context().newCDPSession(p);
 const shot=async()=>Buffer.from((await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:96})).data,'base64');
 for(;;){const c=chunks.shift();if(!c)break;
  await p.evaluate(t=>window.seek(t),c[0]/FPS);await shot();           // warm-up after a jump
  for(let f=c[0];f<c[1];f++)for(let j=0;j<SUB;j++){
   await p.evaluate(t=>window.seek(t),f/FPS+j*SUBDT);
   fs.writeFileSync(path.join(out,'s_'+String(f*SUB+j).padStart(6,'0')+'.jpg'),await shot())}
  done+=c[1]-c[0];const el=(Date.now()-t0)/1000;
  console.log(`w${w} frames ${c[0]}-${c[1]-1}  ${done}/${total}  ${el.toFixed(0)}s  eta ${(el/done*(total-done)).toFixed(0)}s`)}
 await b.close()}
(async()=>{await Promise.all([...Array(WK)].map((_,w)=>worker(w)));console.log('DONE',((Date.now()-t0)/1000).toFixed(0)+'s')})();
