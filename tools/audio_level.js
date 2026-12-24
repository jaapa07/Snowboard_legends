// node audio_level.js <page> <seconds> [port]: loudness of the web build's output, one value per second, to see that sound plays without holes
const { chromium, devices } = require('playwright');
(async () => {
  const [,, page_, secs, port='8765'] = process.argv;
  const b = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']});
  const ctx = await b.newContext({...devices['iPhone 13 landscape']}); const p = await ctx.newPage();
  await p.addInitScript(() => {
    const L = window.__L = {v:[], hole:0, last:0}; const o = AudioNode.prototype.connect; let an=null;
    AudioNode.prototype.connect = function(d,...a){ const r=o.call(this,d,...a); if(d instanceof AudioDestinationNode && !this.__probe){ const c=this.context; if(!an){ an=c.createAnalyser(); an.fftSize=32768; const g=c.createGain(); g.gain.value=0; g.__probe=1; o.call(an,g); o.call(g,c.destination); const buf=new Float32Array(32768); let next=0; setInterval(()=>{ if(c.currentTime<next) return; next=c.currentTime+0.74; an.getFloatTimeDomainData(buf); let s=0,run=0,best=0; for(const x of buf){ s+=x*x; if(Math.abs(x)<1e-5){run++; best=Math.max(best,run);} else run=0; } L.v.push([+(10*Math.log10(s/32768+1e-12)).toFixed(1), Math.round(best/c.sampleRate*1000), +c.currentTime.toFixed(1)]); },50);} o.call(this,an);} return r; };
    const Pw = WebGL2RenderingContext.prototype; for (const n of ['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']) Pw[n]=function(){};
  });
  p.on('pageerror', e => console.log('  pageerror', String(e).slice(0,200)));
  await p.goto(`http://localhost:${port}/${page_}.html`); await p.waitForTimeout(secs*1000);
  const v = await p.evaluate(()=>window.__L.v); console.log(page_, 'level of 0.74 s windows in dB, (longest silence in ms):'); console.log(v.map(x=>x[0]+(x[1]>4?`(${x[1]} ms @${x[2]}s)`:'')).join(' ')); await b.close();
})();
