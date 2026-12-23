// node perf_web.js <page> <seconds> <throttle>: CPU cost per frame of the web build (GPU drawing stubbed out), draws, shader links, hitches
const { chromium, devices } = require('playwright');
(async () => {
  const [,, page_, secs, thr, port='8765'] = process.argv;
  const b = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']});
  const ctx = await b.newContext({...devices['iPhone 13 landscape']}); const p = await ctx.newPage();
  await p.addInitScript(() => {
    const P = WebGL2RenderingContext.prototype; const S = window.__S = {f:[], d:0, tri:0, l:0, tex:0, on:false, marks:[]};
    for (const n of ['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']) { const o = P[n]; P[n] = function(m,...a){ S.d++; const cnt = n.startsWith('drawE')?a[0]:a[1]; const inst = n==='drawElementsInstanced'?a[3]:n==='drawArraysInstanced'?a[2]:1; S.tri += cnt/3*inst; if(!S.on) return o.call(this,m,...a); }; }
    const lk = P.linkProgram; const srcs=new Map(), att=new Map(); const ss=P.shaderSource; P.shaderSource=function(h,t){srcs.set(h,t);return ss.call(this,h,t)}; const as=P.attachShader; P.attachShader=function(g,h){att.set(g,(att.get(g)||[]).concat(h));return as.call(this,g,h)}; S.late=[]; P.linkProgram = function(x){ S.l++; if(performance.now()>7000){const t=srcs.get((att.get(x)||[])[1])||''; const v=srcs.get((att.get(x)||[])[0])||''; S.late.push(Math.round(performance.now())+' '+(t.match(/#define \w+/g)||[]).slice(0,30).join(' ').replace(/#define /g,'')+' || '+(t.match(/uniform [^;]*m_\w+/g)||[]).slice(0,8).join(',')+' || '+(v.match(/m_\w+/g)||[]).filter((a,i,b)=>b.indexOf(a)==i).slice(0,12).join(','))} return lk.call(this,x); };
    const raf = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = cb => raf(t => { const d0=S.d,l0=S.l,t0r=S.tri; const a=performance.now(); cb(t); const e=performance.now(); S.f.push([Math.round(a), +(e-a).toFixed(2), S.d-d0, S.l-l0, Math.round(S.tri-t0r)]); });
  });
  p.on('console', m => { const t=m.text(); if(/T=\d|RACE|SCRIPT|ERROR/.test(t)) p.evaluate(x=>window.__S.marks.push([Math.round(performance.now()),x]), t.slice(0,60)).catch(()=>{}); });
  const c = await ctx.newCDPSession(p); if (+thr>1) await c.send('Emulation.setCPUThrottlingRate',{rate:+thr});
  await p.goto(`http://localhost:${port}/${page_}.html`); await p.evaluate(()=>{window.__S.on=true});
  await p.waitForTimeout(secs*1000);
  const S = await p.evaluate(()=>({f:window.__S.f,marks:window.__S.marks,late:window.__S.late,w:document.querySelector('canvas').width,h:document.querySelector('canvas').height,dpr:devicePixelRatio}));
  await b.close();
  const f=S.f; const last=f.length?f[f.length-1][0]:0; console.log(page_,'canvas',S.w,S.h,'frames',f.length); for(const m of S.marks.slice(0,6)) console.log('  mark',m.join(' '));
  console.log('LATE '+S.late.join('\nLATE '));
  console.log('  EVT '+f.filter(x=>x[3]>0||x[1]>40).slice(0,30).map(x=>`${x[0]}:${x[1]}ms/${x[3]}l`).join(' '));
  for(let t=0;t<last;t+=5000){const g=f.filter(x=>x[0]>=t&&x[0]<t+5000); if(!g.length){console.log(`  ${t/1000}s -`);continue;} const m=g.map(x=>x[1]).sort((a,b)=>a-b); const av=k=>Math.round(g.reduce((s,x)=>s+x[k],0)/g.length); console.log(`  ${t/1000}s n=${g.length} cpu med ${m[m.length>>1]} p95 ${m[Math.floor(m.length*.95)]} max ${m[m.length-1]} draws ${av(2)} tris ${av(4)} links ${g.reduce((s,x)=>s+x[3],0)}`);}
})();
