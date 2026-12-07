const $=id=>document.getElementById(id);
const COLORS=['var(--s1)','var(--s2)','var(--s3)','var(--s4)'],HEX=['#3987e5','#d95926','#199e70','#c98500'];
const MAX=4;
let catalog=[],picked=[],data=null,openHelp=new Set();

// Colour follows the planet: each keeps its slot when others are removed.
function readUrl(){
 const q=new URLSearchParams(location.search),ids=(q.get('ids')||'').split(',').filter(Boolean).slice(0,MAX);
 const slots=(q.get('c')||'').split(',').map(Number);
 picked=[];for(const [i,id] of ids.entries()){let s=Number.isInteger(slots[i])&&slots[i]>=0&&slots[i]<MAX?slots[i]:-1;if(s<0||picked.some(p=>p.slot===s))s=[0,1,2,3].find(n=>!picked.some(p=>p.slot===n));picked.push({id,slot:s});}
 $('grid').value=q.get('grid')||'';
}
function writeUrl(){const q=new URLSearchParams();if(picked.length){q.set('ids',picked.map(p=>p.id).join(','));q.set('c',picked.map(p=>p.slot).join(','));}if($('grid').value)q.set('grid',$('grid').value);history.replaceState(null,'','?'+q);}
const title=id=>(catalog.find(w=>w.id===id)||{}).title||id;
const colorOf=id=>COLORS[picked.find(p=>p.id===id).slot],hexOf=id=>HEX[picked.find(p=>p.id===id).slot];

function renderPicker(){
 const sel=$('add');sel.replaceChildren(new Option(picked.length>=MAX?'Four planets selected':'Add a planet…',''));sel.disabled=picked.length>=MAX;
 for(const w of catalog)if(w.status==='ready'&&!picked.some(p=>p.id===w.id))sel.add(new Option((w.test_run?'[test] ':'')+(w.title||w.id),w.id));
 $('chips').replaceChildren(...picked.map(p=>{const c=document.createElement('span');c.className='chip';const i=document.createElement('i');i.style.background=COLORS[p.slot];const t=document.createElement('span');t.textContent=title(p.id);const b=document.createElement('button');b.type='button';b.setAttribute('aria-label','Remove '+title(p.id));b.textContent='×';b.onclick=()=>{picked=picked.filter(x=>x.id!==p.id);changed(true);};c.append(i,t,b);return c;}));
}
function renderViews(){
 const have=new Set([...$('views').children].map(v=>v.dataset.id));
 for(const v of [...$('views').children])if(!picked.some(p=>p.id===v.dataset.id))v.remove();
 for(const p of picked){if(have.has(p.id))continue;
  const v=document.createElement('div');v.className='view';v.dataset.id=p.id;v.style.setProperty('--c',COLORS[p.slot]);
  const f=document.createElement('iframe');f.src='./?world='+encodeURIComponent(p.id)+'&inspection=1';f.title='3D view of '+title(p.id);f.loading='lazy';
  const cap=document.createElement('div');cap.className='caption';const s=document.createElement('span');s.textContent=title(p.id);const a=document.createElement('a');a.href='./?world='+encodeURIComponent(p.id);a.textContent='Open ↗';cap.append(s,a);v.append(f,cap);$('views').append(v);}
}

function fmt(m,v,row){
 if(v==null)return '—';
 switch(m.fmt){case 'int':return m.key==='color_classes'?`${v} (${row.materials_used})`:Math.round(v).toLocaleString();case 'pct':return (100*v).toFixed(1)+'%';case 'deg':return v.toFixed(1)+'°';case 'bool':return v?'yes':'no';default:return Number(v).toFixed(Number(m.fmt));}
}
// Bars start at zero on a fixed scale per measure, so equal values look equal and small gaps look small.
const SCALES={spectral_slope:[0,5,'0 to 5'],large_scale_share:[0,1,'0 to 100%'],correlation_length:[0,180,'0° to 180°'],mi_long:[0,.2,'0 to 0.2'],zonality:[0,1,'0 to 1'],
 scale_entropy:[0,1,'0 to 1'],nongaussianity:[0,2,'0 to 2'],mi_short:[0,1,'0 to 1'],randomness:[0,1,'0 to 1'],land_fraction:[0,1,'0 to 100%'],bimodality:[0,1,'0 to 1'],coast_dimension:[1,2,'1 to 2'],coupling:[0,1,'0 to 1']};
const band=(v,cuts)=>cuts.find(([lim])=>v<lim)?.[1]??cuts.at(-1)[1];
// What a particular value indicates. Descriptive only: higher is not "better".
const MEANING={
 spectral_slope:v=>band(v,[[1.5,'rough, noise-like terrain: fine detail carries as much weight as broad forms'],[2.5,'a mix of broad forms and detail, similar to Earth (β≈2)'],[3.5,'smooth: broad features dominate, little fine relief'],[1e9,'very smooth: almost all relief is in the largest forms']]),
 large_scale_share:v=>band(v,[[.5,'most relief is regional or local detail rather than continents'],[.8,'continents and basins carry most of the relief, with notable detail'],[1.01,'relief is dominated by continent- and basin-scale features']]),
 correlation_length:v=>band(v,[[10,'elevation changes over short distances: many small features'],[30,'regional-scale features: coherent over tens of degrees'],[1e9,'hemispheric-scale coherence: very broad forms']]),
 mi_long:v=>band(v,[[.02,'distant parts of the surface are essentially independent'],[.08,'weak global arrangement between distant regions'],[1e9,'strong global arrangement: distant regions are related (banding, hemispheres, repetition)']]),
 zonality:v=>band(v,[[.1,'little latitude banding'],[.3,'moderate latitude banding'],[1e9,'strong latitude banding, e.g. climate belts or polar caps']]),
 scale_entropy:v=>band(v,[[.5,'structure concentrated at one scale'],[.8,'structure spread over several scales'],[1.01,'structure present at nearly every scale']]),
 nongaussianity:v=>band(v,[[.3,'topologically like filtered noise: few organised forms'],[1,'some organised forms such as plateaus, ridges or basins'],[1e9,'strongly organised landforms, clearly unlike random terrain']]),
 peaks:v=>`${v} distinct upland${v===1?'':'s'} standing well above their surroundings`,
 basins:v=>`${v} distinct depression${v===1?'':'s'} well below their surroundings`,
 intricacy:v=>`about ${v.toFixed(1)} great circles' worth of boundary between colour classes; higher means more fragmented patterning (noise also scores high)`,
 mi_short:v=>band(v,[[.2,'nearby points often differ: salt-and-pepper patterning'],[.5,'moderately coherent colour patches'],[1.01,'large coherent colour patches']]),
 randomness:v=>band(v,[[.2,'very regular colour map: simple, repetitive or large uniform areas'],[.6,'structured: neither uniform nor random'],[1.01,'close to random colour placement']]),
 color_classes:(v,m)=>`${v} visually distinct surface colours after merging near-identical shades (${m.materials_used} materials used)`,
 land_fraction:v=>`${(100*v).toFixed(0)}% of the surface is land (Earth: 29%)`,
 bimodality:v=>v>.555?'two elevation populations, like continents and ocean floors':'a single elevation population; no clear continent/ocean split',
 coast_dimension:v=>band(v,[[1.1,'smooth coastlines'],[1.35,'Earth-like coastline ruggedness'],[1e9,'very rugged, intricate coastlines']]),
 coupling:v=>band(v,[[.1,'surface colour barely depends on altitude'],[.3,'surface colour partly follows altitude'],[1.01,'surface colour strongly follows altitude, e.g. snow on peaks']]),
 relief_pct:v=>`typical elevation deviates ${v.toFixed(2)}% of the radius from the mean`,
 resolved:v=>v?'each comparison cell spans at least two voxels, so fine-scale numbers are trustworthy':'too coarse for this grid: fine-scale numbers include voxel staircase noise',
 radius:v=>`voxel radius ${v}; context only`,voxels:v=>`${Math.round(v).toLocaleString()} surface voxels; context only, never used in a measure`};
function scaleFor(m,vals){
 if(SCALES[m.key])return SCALES[m.key];
 const hi=Math.max(...vals.filter(v=>typeof v==='number'),0);return [0,hi||1,'0 to the largest value shown'];
}
function cellTip(m,p,v){
 const mean=MEANING[m.key]?MEANING[m.key](v,p.metrics):'';const [lo,hi,label]=scaleFor(m,data.planets.map(q=>q.metrics[m.key]));
 return `<div><i style="background:${colorOf(p.id)}"></i><b>${title(p.id)}</b></div><div><b>${m.label}: ${fmt(m,v,p.metrics)}</b></div>`+(mean?`<div>${mean}.</div>`:'')+`<div class="muted">${m.help}</div>`+(m.group!=='context'&&typeof v==='number'?`<div class="muted">Bar scale: ${label}.</div>`:'');
}
const GROUPS={'large-scale':'Large-scale structure',complexity:'Complexity',earth:'Earth-like comparisons',context:'Context (not used in any measure)'};
function renderTable(){
 const thead=$('metrics').tHead,tbody=$('metrics').tBodies[0];
 const hr=document.createElement('tr');hr.append(Object.assign(document.createElement('th'),{textContent:'Measure'}));
 for(const p of data.planets){const th=document.createElement('th');const i=document.createElement('i');i.style.background=colorOf(p.id);th.append(i,document.createTextNode(title(p.id)));hr.append(th);}
 thead.replaceChildren(hr);tbody.replaceChildren();
 for(const [g,label] of Object.entries(GROUPS)){
  const gr=document.createElement('tr');gr.className='group';const gc=document.createElement('td');gc.colSpan=data.planets.length+1;gc.textContent=label;gr.append(gc);tbody.append(gr);
  for(const m of data.metrics.filter(m=>m.group===g)){
   const tr=document.createElement('tr');const name=document.createElement('td');name.className='name';name.textContent=m.label;name.tabIndex=0;name.setAttribute('role','button');name.setAttribute('aria-expanded',String(openHelp.has(m.key)));
   const toggle=()=>{openHelp.has(m.key)?openHelp.delete(m.key):openHelp.add(m.key);renderTable();};name.onclick=toggle;name.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle();}};tr.append(name);
   const [lo,hi]=scaleFor(m,data.planets.map(p=>p.metrics[m.key]));
   for(const p of data.planets){const v=p.metrics[m.key];const td=document.createElement('td');td.className='value';td.textContent=fmt(m,v,p.metrics);
    if(typeof v==='number'&&m.group!=='context'){const track=document.createElement('div');track.className='track';const b=document.createElement('div');b.className='bar';b.style.background=colorOf(p.id);b.style.width=Math.max(1.5,Math.min(100,100*(v-lo)/((hi-lo)||1)))+'%';track.append(b);td.append(track);}
    if(v!=null){td.tabIndex=0;const show=e=>tip(e,cellTip(m,p,v));td.onpointermove=show;td.onpointerleave=td.onblur=()=>{$('tip').hidden=true;};td.onfocus=()=>{const r=td.getBoundingClientRect();tip({clientX:r.left,clientY:r.bottom},cellTip(m,p,v));};}
    tr.append(td);}
   tbody.append(tr);
   if(openHelp.has(m.key)){const h=document.createElement('tr');h.className='help';const c=document.createElement('td');c.colSpan=data.planets.length+1;c.textContent=m.help;h.append(c);tbody.append(h);}
  }
 }
}

// Small SVG line charts: one y-axis, recessive grid, 2px lines, hover crosshair with per-planet values.
const NS='http://www.w3.org/2000/svg';
function el(tag,attrs){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e;}
function ticks(lo,hi,log){
 if(log){const out=[];for(let e=Math.floor(Math.log10(lo));e<=Math.ceil(Math.log10(hi));e++){const v=10**e;if(v>=lo*0.999&&v<=hi*1.001)out.push(v);}return out.length>=2?out:[lo,hi];}
 const span=hi-lo||1,step=10**Math.floor(Math.log10(span/4)),mult=[1,2,5,10].find(m=>span/(m*step)<=5)*step,out=[];for(let v=Math.ceil(lo/mult)*mult;v<=hi+1e-9;v+=mult)out.push(+v.toFixed(10));return out;
}
const short=v=>Math.abs(v)>=1000||Math.abs(v)<0.01&&v!==0?v.toExponential(0):(+v.toPrecision(3)).toString();
function lineChart(spec){
 const W=340,H=190,L=44,R=10,T=8,B=30,box=document.createElement('div');box.className='chart';
 box.append(Object.assign(document.createElement('h3'),{textContent:spec.title}),Object.assign(document.createElement('p'),{textContent:spec.note}));
 const pts=spec.series.flatMap(s=>s.x.map((x,i)=>[x,s.y[i]])).filter(([x,y])=>Number.isFinite(x)&&Number.isFinite(y)&&(!spec.logX||x>0)&&(!spec.logY||y>0));
 const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);let [x0,x1]=[Math.min(...xs),Math.max(...xs)],[y0,y1]=[Math.min(...ys),Math.max(...ys)];
 if(!spec.logY&&spec.zeroY!==false){y0=Math.min(0,y0);}if(y1===y0)y1=y0+1;
 const tx=v=>spec.logX?Math.log10(v):v,ty=v=>spec.logY?Math.log10(v):v;
 const sx=v=>L+(tx(v)-tx(x0))/(tx(x1)-tx(x0)||1)*(W-L-R),sy=v=>H-B-(ty(v)-ty(y0))/(ty(y1)-ty(y0)||1)*(H-T-B);
 const svg=el('svg',{viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':spec.title});
 for(const v of ticks(y0,y1,spec.logY)){svg.append(el('line',{x1:L,x2:W-R,y1:sy(v),y2:sy(v),stroke:'#26383c','stroke-width':1}));const t=el('text',{x:L-6,y:sy(v)+3,'text-anchor':'end','font-size':9,fill:'#92a4a8'});t.textContent=short(v);svg.append(t);}
 for(const v of ticks(x0,x1,spec.logX)){const t=el('text',{x:sx(v),y:H-B+13,'text-anchor':'middle','font-size':9,fill:'#92a4a8'});t.textContent=short(v);svg.append(t);}
 const xl=el('text',{x:(L+W-R)/2,y:H-4,'text-anchor':'middle','font-size':9,fill:'#92a4a8'});xl.textContent=spec.xLabel;svg.append(xl);
 for(const s of spec.series){const d=s.x.map((x,i)=>[x,s.y[i]]).filter(([x,y])=>Number.isFinite(x)&&Number.isFinite(y)&&(!spec.logX||x>0)&&(!spec.logY||y>0)).map(([x,y],i)=>(i?'L':'M')+sx(x).toFixed(1)+' '+sy(y).toFixed(1)).join('');
  svg.append(el('path',{d,fill:'none',stroke:s.hex,'stroke-width':2,'stroke-dasharray':s.dash?'4 3':'none','stroke-linejoin':'round',opacity:s.dash?.75:1}));}
 const cross=el('line',{y1:T,y2:H-B,stroke:'#92a4a8','stroke-width':1,visibility:'hidden'});svg.append(cross);
 const hit=el('rect',{x:L,y:T,width:W-L-R,height:H-T-B,fill:'transparent'});svg.append(hit);
 hit.addEventListener('pointermove',e=>{const r=svg.getBoundingClientRect(),px=(e.clientX-r.left)/r.width*W;cross.setAttribute('x1',px);cross.setAttribute('x2',px);cross.setAttribute('visibility','visible');
  const rows=spec.series.filter(s=>!s.dash||spec.showDashInTip).map(s=>{let best=0,bd=1e9;s.x.forEach((x,i)=>{const d=Math.abs(sx(x)-px);if(d<bd){bd=d;best=i;}});return `<div><i style="background:${s.hex}"></i>${s.name}: ${short(s.y[best])} at ${short(s.x[best])}</div>`;});
  tip(e,rows.join(''));});
 hit.addEventListener('pointerleave',()=>{cross.setAttribute('visibility','hidden');$('tip').hidden=true;});
 box.append(svg);const lg=document.createElement('div');lg.className='legend';
 for(const s of spec.series.filter(s=>!s.dash)){const sp=document.createElement('span');const i=document.createElement('i');i.style.background=s.hex;sp.append(i,document.createTextNode(s.name));lg.append(sp);}
 if(spec.dashNote){const sp=document.createElement('span');sp.textContent='dashed: '+spec.dashNote;lg.append(sp);}
 box.append(lg);return box;
}
function tip(e,html){const t=$('tip');t.innerHTML=html;t.hidden=false;const x=Math.max(8,Math.min(e.clientX+14,innerWidth-t.offsetWidth-8));let y=e.clientY+14;if(y+t.offsetHeight>innerHeight-8)y=Math.max(8,e.clientY-t.offsetHeight-10);t.style.left=x+'px';t.style.top=y+'px';}

function renderCharts(){
 const P=data.planets,name=p=>title(p.id),hex=p=>hexOf(p.id);
 const charts=[
  {title:'Elevation power spectrum',note:'Share of elevation variance at each spherical-harmonic degree ℓ (feature size ≈ 180°/ℓ). Steeper falls mean smoother terrain.',xLabel:'degree ℓ',logX:true,logY:true,series:P.map(p=>({name:name(p),hex:hex(p),x:p.curves.spectrum.ell,y:p.curves.spectrum.power}))},
  {title:'Elevation correlation by distance',note:'How alike elevations are at a given angular separation. The 1/e crossing is the correlation length.',xLabel:'separation (degrees)',zeroY:false,series:P.map(p=>({name:name(p),hex:hex(p),x:p.curves.correlation.deg,y:p.curves.correlation.value}))},
  {title:'Colour dependence by distance',note:'Mutual information between surface colour classes at a given separation, as a fraction of colour entropy. A long flat tail above zero means long-range order.',xLabel:'separation (degrees)',series:P.map(p=>({name:name(p),hex:hex(p),x:p.curves.mi.deg,y:p.curves.mi.value}))},
  {title:'Structure beyond noise (Euler characteristic)',note:'Topology of the terrain above each standardised elevation level (solid) against random terrain with the same spectrum (dashed). The gap is organised structure.',xLabel:'elevation level (σ)',zeroY:false,dashNote:'matched random terrain',series:P.flatMap(p=>[{name:name(p),hex:hex(p),x:p.curves.euler.level,y:p.curves.euler.planet},{name:name(p)+' (random)',hex:hex(p),dash:true,x:p.curves.euler.level,y:p.curves.euler.surrogate}])},
  {title:'Variance across scales',note:'Share of elevation variance at each dyadic scale, from grid cells to hemispheres. A flat profile means structure at every scale.',xLabel:'scale (degrees)',logX:true,series:P.map(p=>({name:name(p),hex:hex(p),x:p.curves.dyadic.scale_deg,y:p.curves.dyadic.share}))},
  {title:'Hypsometry',note:'Fraction of the surface above each elevation (0 = lowest 1%, 1 = highest 1%). A step suggests distinct continents and ocean floors.',xLabel:'normalised elevation',series:P.map(p=>({name:name(p),hex:hex(p),x:p.curves.hypsometry.x,y:p.curves.hypsometry.area}))},
 ];
 $('charts').replaceChildren(...charts.map(lineChart));
}

function renderMaps(){
 const mode=document.querySelector('input[name=map]:checked').value;
 $('maps').replaceChildren(...data.planets.map(p=>{
  const m=p.maps,box=document.createElement('div');box.className='map';box.style.setProperty('--c',colorOf(p.id));
  const c=document.createElement('canvas');c.width=m.ncol;c.height=m.nlat;const ctx=c.getContext('2d'),img=ctx.createImageData(m.ncol,m.nlat);
  const ev=m.elevation,lo=Math.min(...ev),hi=Math.max(...ev);
  for(let r=0;r<m.nlat;r++)for(let q=0;q<m.ncol;q++){const src=r*m.ncol+q,dst=((m.nlat-1-r)*m.ncol+q)*4;
   const col=mode==='classes'?m.class_colors[m.classes[src]]:(v=>[v,v,v])(Math.round(255*(ev[src]-lo)/((hi-lo)||1)));
   img.data.set([col[0],col[1],col[2],255],dst);}
  ctx.putImageData(img,0,0);const cap=document.createElement('div');cap.textContent=title(p.id);box.append(c,cap);return box;}));
}

async function analyse(){
 renderPicker();renderViews();writeUrl();
 if(!picked.length){$('results').hidden=true;$('status').textContent='Add planets to compare their structure and complexity.';return;}
 $('status').textContent='Analysing… (a few seconds per planet the first time; results are cached)';
 try{
  const q=new URLSearchParams({ids:picked.map(p=>p.id).join(',')});if($('grid').value)q.set('grid',$('grid').value);
  const r=await fetch('/api/analysis?'+q,{cache:'no-store'}),j=await r.json();if(!r.ok)throw Error(j.error||'Analysis failed');
  data=j;const unresolved=j.planets.filter(p=>!p.metrics.resolved).map(p=>title(p.id));
  $('status').textContent=`Compared on a ${j.grid} × ${2*j.grid} grid.`+(unresolved.length?` Too coarse to resolve this grid: ${unresolved.join(', ')}. Its fine-scale numbers include voxel staircase noise; pick a coarser grid.`:' Every planet resolves it.');
  $('results').hidden=false;renderTable();renderCharts();renderMaps();
 }catch(e){$('status').textContent=e.message;}
}
function changed(){analyse();}
$('add').onchange=()=>{const id=$('add').value;if(!id)return;const slot=[0,1,2,3].find(n=>!picked.some(p=>p.slot===n));picked.push({id,slot});changed();};
$('grid').onchange=changed;
for(const r of document.querySelectorAll('input[name=map]'))r.onchange=()=>data&&renderMaps();
readUrl();
fetch('/api/gallery',{cache:'no-store'}).then(r=>r.json()).then(j=>{catalog=j.worlds;analyse();}).catch(e=>{$('status').textContent='Could not load planets: '+e.message;});
