const $=id=>document.getElementById(id),fmt=n=>Math.round(n||0).toLocaleString();
let selected=new URLSearchParams(location.search).get('run')||'',current=null,busy=false,history=[],lastHistory=0,pending=false;
const rows=new Map();
function workerRow(a){
 if(rows.has(a.id))return rows.get(a.id);
 const root=document.createElement('div');root.className='agent'+(a.id==='coordinator'?' coordinator':'');
 const name=document.createElement('div'),label=document.createElement('span'),state=document.createElement('small'),tokens=document.createElement('div'),meta=document.createElement('small'),number=document.createElement('span'),rate=document.createElement('div'),value=document.createElement('span'),bar=document.createElement('div'),fill=document.createElement('i');
 label.className='agent-name';tokens.className='agent-tokens';rate.className='agent-rate';bar.className='bar';bar.append(fill);name.append(label,state);tokens.append(number,meta);rate.append(value,bar);root.append(name,tokens,rate);$('agentRows').append(root);const r={root,label,state,number,meta,value,fill};rows.set(a.id,r);return r;
}
function render(s){
 current=s;document.body.classList.toggle('has-run',s.status!=='idle');$('mapFigure').hidden=!s.map_url;if(s.map_url&&$('planetMap').getAttribute('src')!==s.map_url)$('planetMap').src=s.map_url;const running=['starting','planning','build','review','running','compiling'].includes(s.status);
 $('runTitle').textContent=s.title||'Watch a world take shape.';$('phase').textContent=(s.status==='idle'?'Ready':s.status)+(s.requirement_checks?` · checks ${s.requirement_checks[0]}/${s.requirement_checks[1]}`:'')+(s.rounds&&s.rounds.length?` · review ${s.rounds.length}`:'');
 $('completionNotice').hidden=s.status!=='complete';$('completionNotice').textContent=s.status==='complete'?`Build complete: ${s.built}/${s.total} assignments, ${fmt(s.actual_voxels)} voxels. Dark tiles are outside the assigned task areas, not unfinished work.${s.unfinished_reviews?' '+s.unfinished_reviews+' local review repair(s) did not commit; the original terrain was retained and final inspection approved the planet.':''}`:'';
 $('regionCount').textContent=`${s.built||0} / ${s.total??0} assignments`;$('totalTokens').textContent=fmt(s.output_tokens);$('active').textContent=`${s.active_requests||0} / ${s.settings?.workers||8}`;
 const seconds=s.elapsed||0;$('elapsed').textContent=`${Math.floor(seconds/60)}:${String(Math.floor(seconds%60)).padStart(2,'0')} elapsed`;$('average').textContent=`${fmt(seconds?(s.output_tokens||0)/seconds:0)} tok/s`;
 $('totalRate').textContent=`${fmt(s.tps)} tok/s`;$('totalFill').style.width=Math.min(100,(s.tps||0)/Math.max(1500,s.tps||0)*100)+'%';$('totalMeter').setAttribute('aria-valuenow',Math.round(s.tps||0));$('totalMeter').setAttribute('aria-valuemax',Math.max(1500,Math.round(s.tps||0)));
 $('retryCount').textContent=`${s.retries||0} rejected proposals`;
 const agents=s.agents||[],scale=Math.max(200,...agents.map(a=>a.tps));
 for(const a of agents){const r=workerRow(a);r.root.hidden=false;r.label.textContent=a.label;r.state.textContent=a.state+(a.job?' · '+a.job:'');r.number.textContent=fmt(a.tokens);r.meta.textContent=`${a.requests} requests · ${a.commits} commits · ${a.retries} retries`;r.value.textContent=`${(a.tps||0).toFixed(1)} tok/s`;r.fill.style.width=100*(a.tps||0)/scale+'%';}
 for(const [id,r]of rows)r.root.hidden=!agents.some(a=>a.id===id);
 $('openPlanet').hidden=s.status!=='complete';if(s.url)$('openPlanet').href=s.url;
 for(const [id,file] of [['qualityReport','quality.json'],['toolkitReport','toolkit.json']]){const link=$(id);link.hidden=s.status!=='complete'||s.settings?.mode!=='workspace';if(s.id)link.href='/worlds/'+s.id+'/'+file;}
 $('report').hidden=!s.report_url||running;if(s.report_url)$('report').href=s.report_url;
 $('runError').hidden=!s.error;$('runError').textContent=s.error||'';
 $('targetActual').textContent=s.settings?`Target ${fmt(s.settings.target_voxels)} voxels · radius ${s.settings.radius}${s.settings.mode==='workspace'?' · foundation '+(s.settings.foundation||'unversioned'):''} · seed ${s.settings.seed}${s.actual_voxels?' · actual '+fmt(s.actual_voxels):''}`:'';
 $('activity').replaceChildren(...(s.events||[]).slice().reverse().map(e=>{const li=document.createElement('li');li.textContent=`${e.elapsed.toFixed(1)}s · ${e.job||'Planner'} · ${e.type.replaceAll('_',' ')}${e.message?' — '+e.message:''}`;return li;}));
 if(selected===''||selected===history.at(-1)?.id)busy=running;
 $('startBuild').disabled=pending;$('startBuild').textContent=busy?'Add to queue ↗':'Build planet ↗';
 const live=running&&(selected===''||selected===history.at(-1)?.id);$('stopBuild').hidden=!live;
 if(live){$('stopBuild').disabled=!!s.stop_requested;$('stopBuild').textContent=s.stop_requested?'Stopping after current work…':'Stop after current work';}
}
async function getQueue(){
 const r=await fetch('/api/queue',{cache:'no-store'});if(!r.ok)return;const queue=await r.json();
 $('queuePanel').hidden=!queue.length;
 $('queueList').replaceChildren(...queue.map((job,i)=>{const li=document.createElement('li');const t=document.createElement('span');const prompt=job.settings.instructions||'Model chooses the planet';t.textContent=`${i+1}. ${prompt.length>70?prompt.slice(0,70)+'…':prompt} · ${job.settings.mode==='workspace'?'workspace':'recipes'}`;const b=document.createElement('button');b.type='button';b.className='link';b.textContent='Remove';b.onclick=async()=>{await post('/api/queue/'+encodeURIComponent(job.id)+'/remove');getQueue();};li.append(t,b);return li;}));
}
async function post(path,body){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});const j=await r.json().catch(()=>({}));if(!r.ok)throw Error(j.error||'Request failed');return j;}
async function getHistory(){const response=await fetch('/api/builds',{cache:'no-store'});if(!response.ok)throw Error('Cannot read run history');history=await response.json();const latest=history.at(-1);busy=latest&&['starting','planning','build','review','running','compiling'].includes(latest.status);$('runSelect').replaceChildren(new Option('Latest run',''),...history.slice().reverse().map(r=>new Option(`${r.title} · ${r.status}`,r.id)));$('runSelect').value=selected;const library=$('libraryRun'),previous=library.value;library.replaceChildren(new Option('Fresh start — no inherited tools',''),...history.filter(r=>r.status==='complete'&&r.settings.mode==='workspace').map(r=>new Option(r.title,r.id)));library.value=previous;lastHistory=Date.now();}
async function poll(){
 try{if(Date.now()-lastHistory>5000){await getHistory();await getQueue();}const response=await fetch('/api/status'+(selected?'?id='+encodeURIComponent(selected):''),{cache:'no-store'});if(!response.ok)throw Error('Cannot read build status');render(await response.json());$('connection').textContent='Connected · updates every 2s';}
 catch(e){$('connection').textContent='Disconnected · retrying';$('formMessage').textContent=e.message;}
 setTimeout(poll,document.hidden?10000:2000);
}
$('runSelect').addEventListener('change',async()=>{selected=$('runSelect').value;historyReplace();lastHistory=0;});
function historyReplace(){historySafeReplace(selected?'?run='+encodeURIComponent(selected):location.pathname);}
function historySafeReplace(url){window.history.replaceState(null,'',url);}
const trackBudgets={recipes:{tokens:1500000,seconds:3600},workspace:{tokens:300000,seconds:1800}};
let formTrack='recipes';
function updateTrack(){
 trackBudgets[formTrack]={tokens:$('tokenBudget').value,seconds:$('timeLimit').value};formTrack=$('mode').value;
 const workspace=formTrack==='workspace';$('workspaceSettings').hidden=!workspace;$('workspaceSettings').disabled=!workspace;
 $('tokenBudget').value=trackBudgets[formTrack].tokens;$('timeLimit').value=trackBudgets[formTrack].seconds;
 $('trackHint').textContent=workspace?'Experimental: agents write arbitrary geometry code. Builds can fail or produce poor planets; this track is under development.':'The established planet builder: agents use terrain recipes and visual review. The open code workspace is experimental and can fail or produce poor planets.';
 $('promptHint').textContent=workspace?'No continent count, water coverage, material palette or feature list is imposed. Unspecified choices belong to the model.':'The recipe track uses predefined terrain and materials, three continents and broad oceans. Instructions guide the agents within those limits.';
}
$('mode').addEventListener('change',updateTrack);updateTrack();
$('buildForm').addEventListener('submit',async e=>{
 e.preventDefault();if(pending)return;pending=true;$('startBuild').disabled=true;$('formMessage').textContent=busy?'Adding to the queue…':'Starting local agents…';
 const data={mode:$('mode').value,token_budget:Number($('tokenBudget').value),time_limit:Number($('timeLimit').value),target_voxels:Number($('target').value),workers:Number($('workers').value),instructions:$('instructions').value};
 if(data.mode==='workspace'){
  Object.assign(data,{foundation:$('foundation').value,thinking:$('thinking').checked,plan_tokens:Number($('planTokens').value),code_tokens:Number($('codeTokens').value),constraints:{},max_tasks:Number($('taskLimit').value),extent:Number($('extent').value),library_run:$('libraryRun').value});
  if($('continents').value!=='')data.constraints.continents=Number($('continents').value);
  if($('oceanPercent').value!=='')data.constraints.ocean_percent=Number($('oceanPercent').value);
 }
 if($('seed').value!=='')data.seed=Number($('seed').value);
 try{const result=await post('/api/builds',data);if(result.started){selected=result.run.id;busy=true;historyReplace();lastHistory=0;$('formMessage').textContent='Build launched. You can close this page and return later.';}else{$('formMessage').textContent=`Queued at position ${result.position}. It starts automatically when the GPU is free.`;getQueue();}}
 catch(e){$('formMessage').textContent=e.message;}finally{pending=false;$('startBuild').disabled=false;}
});
const canvas=$('globe'),ctx=canvas.getContext('2d');let yaw=.5,pitch=-.2,spin=true,drag=null,lastFrame=0;
$('rotate').onclick=()=>{spin=!spin;$('rotate').textContent=spin?'Pause rotation':'Resume rotation';$('rotate').setAttribute('aria-pressed',String(spin));};
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};canvas.onpointerup=canvas.onpointercancel=()=>drag=null;
canvas.onpointermove=e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.008;pitch=Math.max(-1.4,Math.min(1.4,pitch+(e.clientY-drag[1])*.008));drag=[e.clientX,e.clientY];};
const colors={unassigned:'#172b37',queued:'#304652',working:'#e2b570',built:'#81c5a1',reviewed:'#a6ddbf',reviewing:'#79b9e3',retrying:'#d88573'};
function draw(t){requestAnimationFrame(draw);if(document.hidden||t-lastFrame<50)return;const dt=Math.min(100,t-lastFrame);lastFrame=t;if(spin&&!drag)yaw+=dt*.00007;
 const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(2,devicePixelRatio||1);if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);const radius=Math.min(w*.39,h*.43),cx=w/2,cy=h/2;
 function rotate(v){const x=v[0]*Math.cos(yaw)+v[2]*Math.sin(yaw),z=-v[0]*Math.sin(yaw)+v[2]*Math.cos(yaw);return [x,v[1]*Math.cos(pitch)-z*Math.sin(pitch),v[1]*Math.sin(pitch)+z*Math.cos(pitch)];}
 ctx.beginPath();ctx.arc(cx,cy,radius,0,2*Math.PI);ctx.fillStyle='#10242e';ctx.fill();ctx.strokeStyle='#416269';ctx.stroke();
 const tiles=(current?.tiles||[]).map(tile=>({...tile,z:rotate(tile.center)[2]})).filter(tile=>tile.z>0).sort((a,b)=>a.z-b.z);
 for(const tile of tiles){const points=tile.corners.map(rotate);ctx.beginPath();points.forEach((p,i)=>{const x=cx+radius*p[0],y=cy-radius*p[1];i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.closePath();ctx.fillStyle=colors[tile.state]||colors.unassigned;ctx.globalAlpha=.45+.55*tile.z;ctx.fill();ctx.strokeStyle='#09161b';ctx.lineWidth=.8;ctx.stroke();}ctx.globalAlpha=1;
 if(!tiles.length){ctx.fillStyle='#829ba3';ctx.font='13px system-ui';ctx.textAlign='center';ctx.fillText('Launch a build to see regional progress',cx,cy);}
}
requestAnimationFrame(draw);poll();

$('stopBuild').onclick=async()=>{const id=selected||history.at(-1)?.id;if(!id)return;$('stopBuild').disabled=true;try{await post('/api/builds/'+encodeURIComponent(id)+'/stop');$('formMessage').textContent='Stopping: workers finish their current requests, then whatever is built is published.';}catch(e){$('formMessage').textContent=e.message;$('stopBuild').disabled=false;}};
