const $=id=>document.getElementById(id);
let worlds=[];const chosen=new Set();
const READY=new Set(['ready']);
const fmt=n=>n==null?'':n>=1e6?(n/1e6).toFixed(1)+'M':n>=1e3?Math.round(n/1e3)+'k':String(n);
const date=t=>t?new Date(t*1000).toLocaleDateString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):'';
const minutes=s=>s?Math.round(s/60)+' min':'';

function tag(text,cls=''){const s=document.createElement('span');s.className='tag '+cls;s.textContent=text;return s;}

function card(w){
 const ready=READY.has(w.status);
 const el=document.createElement(ready?'a':'div');el.className='card'+(ready?'':' inactive');
 if(ready)el.href=w.url;
 const thumb=document.createElement('div');thumb.className='thumb';
 if(w.thumb){const img=new Image();img.src=w.thumb;img.alt='';img.loading='lazy';thumb.append(img);}
 else{const p=document.createElement('span');p.className='placeholder';p.textContent=w.status==='building'?'Building…':ready?'No preview':'No planet';thumb.append(p);}
 const body=document.createElement('div');body.className='card-body';
 const h=document.createElement('h3');h.textContent=w.title||w.id;body.append(h);
 if(w.prompt){const p=document.createElement('p');p.className='prompt';p.textContent=w.prompt;body.append(p);}
 const stats=document.createElement('div');stats.className='stats';
 for(const s of [w.voxels&&fmt(w.voxels)+' voxels',w.output_tokens&&fmt(w.output_tokens)+' tokens',minutes(w.wall_seconds),date(w.finished||w.started)])if(s){const i=document.createElement('span');i.textContent=s;stats.append(i);}
 body.append(stats);
 const tags=document.createElement('div');tags.className='tags';
 if(w.mode)tags.append(tag(w.mode==='workspace'?'Open workspace':'Recipes'));
 if(w.checks)tags.append(tag(`Checks ${w.checks.passed}/${w.checks.total}`,w.checks.passed===w.checks.total?'good':'warn'));
 if(w.stopped_early)tags.append(tag('Stopped early','warn'));
 if(w.test_run)tags.append(tag('Test run'));
 if(!ready)tags.append(tag(w.status==='building'?'Building':w.status==='stopped'?'Stopped':'Failed',w.status==='building'?'':'bad'));
 body.append(tags);
 if(ready){
  // A button inside the card link: handle it without following the link.
  const pick=document.createElement('button');pick.type='button';pick.className='pick'+(chosen.has(w.id)?' on':'');pick.textContent=chosen.has(w.id)?'✓ Comparing':'+ Compare';pick.setAttribute('aria-pressed',String(chosen.has(w.id)));
  pick.onclick=e=>{e.preventDefault();e.stopPropagation();if(chosen.has(w.id))chosen.delete(w.id);else if(chosen.size<4)chosen.add(w.id);render();};
  thumb.style.position='relative';thumb.append(pick);
 }
 el.append(thumb,body);return el;
}

function render(){
 const q=$('search').value.trim().toLowerCase(),track=$('track').value,failed=$('showFailed').checked,tests=$('showTests').checked;
 const shown=worlds.filter(w=>(failed||READY.has(w.status))&&(tests||!w.test_run)&&(!track||w.mode===track)&&(!q||((w.title||'')+' '+(w.prompt||'')).toLowerCase().includes(q)));
 $('grid').replaceChildren(...shown.map(card));
 $('compareBar').hidden=!chosen.size;$('compareCount').textContent=`${chosen.size} selected${chosen.size>=4?' (maximum)':''}`;$('compareGo').href='compare.html?ids='+[...chosen].map(encodeURIComponent).join(',');
 const hidden=worlds.length-shown.length;
 $('count').textContent=`${shown.length} planet${shown.length===1?'':'s'}`+(hidden?` · ${hidden} hidden by filters`:'');
}

async function load(){
 try{
  const r=await fetch('/api/gallery',{cache:'no-store'});worlds=(await r.json()).worlds;render();
  const s=await (await fetch('/api/status',{cache:'no-store'})).json();
  const active=!['idle','complete','failed','interrupted','stopped'].includes(s.status);
  $('building').textContent=(active?'Building: '+(s.title||'new planet'):'')+(s.queue&&s.queue.length?` · ${s.queue.length} queued`:'');
 }catch(e){$('count').textContent='Could not load the gallery: '+e.message;}
}
for(const id of ['search','track','showFailed','showTests'])$(id).addEventListener('input',render);
load();setInterval(load,15000);

$('compareClear').onclick=()=>{chosen.clear();render();};
