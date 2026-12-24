// node audio_web.js <page> <seconds> [port]: memory held by decoded sounds in the web build
const { chromium, devices } = require('playwright');
(async () => {
  const [,, page_, secs, port='8765'] = process.argv;
  const b = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--js-flags=--expose-gc']});
  const ctx = await b.newContext({...devices['iPhone 13 landscape']}); const p = await ctx.newPage();
  await p.addInitScript(() => {
    const A = window.__A = {n:0, bytes:0, ms:0, big:[], refs:[]};
    const P = BaseAudioContext.prototype, o = P.createBuffer; P.createBuffer = function(c,l,r){ const x=o.call(this,c,l,r); A.n++; A.bytes+=c*l*4; A.refs.push([new WeakRef(x), c*l*4, l/r]); if(l/r>20) A.big.push([Math.round(performance.now()), +(l/r).toFixed(1), r, +(c*l*4/1e6).toFixed(1)]); return x; };
    const Pw = WebGL2RenderingContext.prototype; for (const n of ['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']) Pw[n]=function(){};
  });
  p.on('console', m => { const t=m.text(); if(/SCRIPT|ERROR|RACE_RESULT/.test(t)) console.log('  console', t.slice(0,140)); });
  p.on('pageerror', e => console.log('  pageerror', String(e).slice(0,200)));
  await p.goto(`http://localhost:${port}/${page_}.html`); const S = +secs; 
  for (let k=1;k<=3;k++) { await p.waitForTimeout(S*1000/3); const r = await p.evaluate(async()=>{ for(let i=0;i<3;i++){ window.gc&&window.gc(); await new Promise(r=>setTimeout(r,60)); } const A=window.__A; let alive=0,na=0,long=0; for(const [w,b,d] of A.refs) if(w.deref()){alive+=b;na++; if(d>20) long+=b;} return {t:Math.round(performance.now()/1000), created:A.n, createdMB:+(A.bytes/1e6).toFixed(1), aliveN:na, aliveMB:+(alive/1e6).toFixed(1), songsMB:+(long/1e6).toFixed(1), big:A.big, heapMB:+(performance.memory.usedJSHeapSize/1e6).toFixed(0)}}); console.log(page_, JSON.stringify(r)); }
  await b.close();
})();
