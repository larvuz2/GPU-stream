// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Draws a king who is a cook upside down in the real VectorCraft, and turns him by half in twelve steps:
//   node king.ts <output folder> <address of `npm run dev` in moody/web>
const { chromium } = require('playwright'); const fs=require('fs'); const [dir,site]=process.argv.slice(2);
(async()=>{
 const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
 const page=await b.newPage({viewport:{width:1100,height:1000}});
 await page.route('**/__host',r=>r.fulfill({contentType:'text/html',body:'<iframe src="/engines/vectorcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>'}));
 await page.goto(site+'/__host'); await page.waitForFunction(()=>frames[0].vectorcraft,null,{timeout:60000});
 const run=async(c,p={})=>{const o=await page.evaluate(async([c,p])=>{const v=await frames[0].vectorcraft.request('engine.execute',{command:c,params:p});return typeof v==='string'?v:JSON.stringify(v??null)},[c,p]);try{return JSON.parse(o)}catch{return o}};
 await run('file.new',{name:'king',width:800,height:1000,units:'Points'});
 const ids=[];
 const P=async(d,fill,stroke,w=10)=>{const id=(await run('path.create',{d})).id;await run('paint.setFill',fill?{ids:[id],color:fill}:{ids:[id],none:true});if(stroke){await run('paint.setStroke',{ids:[id],color:stroke,width:w})}else await run('paint.setStroke',{ids:[id],none:true});ids.push(id);return id};
 const ink='#2b2030';
 const circ=(x,y,r,ry=r)=>`M ${x-r} ${y} C ${x-r} ${y-ry*.5523} ${x-r*.5523} ${y-ry} ${x} ${y-ry} C ${x+r*.5523} ${y-ry} ${x+r} ${y-ry*.5523} ${x+r} ${y} C ${x+r} ${y+ry*.5523} ${x+r*.5523} ${y+ry} ${x} ${y+ry} C ${x-r*.5523} ${y+ry} ${x-r} ${y+ry*.5523} ${x-r} ${y} Z`;
 // the crown, seen the other way round a pointed collar
 await P('M 215 300 L 180 110 L 290 200 L 400 80 L 510 200 L 620 110 L 585 300 Z','#e0a52c',ink);
 // the beard, seen the other way round a cook's hat
 await P('M 215 640 C 120 660 110 780 200 800 C 190 900 310 940 370 890 C 420 950 560 920 570 830 C 690 820 700 670 585 640 Z','#fbf7ee',ink);
 await P('M 215 290 C 190 400 190 540 215 660 L 585 660 C 610 540 610 400 585 290 Z','#f0b48c',ink);
 await P(circ(400,408,34,26),'#e08a6c',ink,8);       // his knot of anger, the cook's nose
 await P(circ(400,560,44,34),'#e08a6c',ink,8);       // his nose, the cook's brow
 for (const x of [305,495]) { await P(circ(x,480,34),'#ffffff',ink,8); await P(circ(x,480,14),ink,null); }
 await P('M 265 350 C 330 305 470 305 535 350',null,ink,14);  // his forehead's fold, the cook's laugh
 await P('M 250 650 C 300 590 500 590 550 650 C 500 632 300 632 250 650 Z','#fbf7ee',ink,8); // his mustache, the hat's edge
 const save=async n=>{const o=await run('document.export',{format:'png',artboard:0,width:800});if(!o.dataBase64)throw Error(JSON.stringify(o).slice(0,300));fs.writeFileSync(`${dir}/${n}.png`,Buffer.from(o.dataBase64,'base64'))};
 await save('k0'); console.log(JSON.stringify(await run('object.group',{ids})));
 const steps=12; 
 for(let i=1;i<=steps;i++){await run('object.rotate',{ids,angle:-180/steps,origin:[400,500]}); if(i%3===0)await save('k'+i*15)}
 await run('view.fitAll'); await page.waitForTimeout(2000); await page.screenshot({path:dir+'/ui.png'}); await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
