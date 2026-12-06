// usage: node covers.js  -> out/couverture-reel-modele-2.png and out/couverture-reel-modele-3.png (1080x1920 stills for the Reel cover)
const {chromium}=require('playwright');const fs=require('fs');fs.mkdirSync(__dirname+'/out',{recursive:true});
const JOBS=[
 // Modèle 2 : sommaire + accroche, contenu descendu de 56 px pour rester dans le recadrage 3:4 de la grille
 {anim:'anim2',t:5.95,out:'couverture-reel-modele-2.png',tweak:()=>{document.getElementById('cam').style.transform='translateY(56px) scale(1.02)'}},
 // Modèle 3 : bandes + étiquette « 5 thèmes », avec la signature Bwat Sekrèm Talks ajoutée en bas
 {anim:'anim3',t:5.9,out:'couverture-reel-modele-3.png',tweak:()=>{const cam=document.getElementById('cam');cam.style.transform='scale(1.02)';document.getElementById('icf').style.display='none';   // no confetti on the still
   if(document.getElementById('cvp'))return;const d=document.createElement('div');d.id='cvp';d.style.cssText='position:absolute;left:0;right:0;top:1534px;display:flex;justify-content:center';
   d.innerHTML='<div style="display:flex;align-items:center;gap:20px;height:118px;background:#071A30;border-radius:99px;padding:0 48px 0 28px;color:#fff"><img src="img/bst-blanc.png" style="width:74px;display:block"><b style="font:700 38px/1.05 \'Bricolage Grotesque\';letter-spacing:-.01em;text-align:left">Bwat Sekrèm<span style="display:block;font:500 20px \'DM Sans\';letter-spacing:.26em;margin-top:5px;opacity:.85">TALKS</span></b></div>';
   cam.appendChild(d)}},
];
(async()=>{const b=await chromium.launch({args:['--disable-checker-imaging']});
 for(const j of JOBS){const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  await p.goto('file://'+__dirname+'/'+j.anim+'/index.html',{waitUntil:'load'});await p.evaluate(()=>window.ready);
  const set=async()=>{await p.evaluate(t=>window.seek(t),j.t);await p.evaluate(j.tweak)};
  for(let i=0;i<3;i++){await set();await p.screenshot({type:'png'})}      // warm-up captures: the first one after a jump can be stale
  await set();await p.screenshot({path:__dirname+'/out/'+j.out,type:'png'});await p.close();console.log(j.out)}
 await b.close()})();
