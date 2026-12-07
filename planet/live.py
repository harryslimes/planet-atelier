"""Independent, incremental reader of compact run events. Never reads request bodies."""
import json,time
from collections import deque
from pathlib import Path
from world import direction

class LiveRun:
 def __init__(self,path,workers=8):
  self.path=Path(path);self.offset=0;self.world_mtime=0;self.last_world_read=0
  self.agents={str(i):dict(id=str(i),label=f'Worker {i+1}',tokens=0,prompt_tokens=0,requests=0,errors=0,retries=0,commits=0,job='',state='idle') for i in range(workers)}
  self.agents['coordinator']=dict(id='coordinator',label='Planning / global review',tokens=0,prompt_tokens=0,requests=0,errors=0,retries=0,commits=0,job='',state='idle')
  self.recent=deque();self.active={};self.jobs={};self.tiles=[];self.title='Planning a new world';self.phase='starting';self.built=0;self.total=192;self.events=deque(maxlen=10);self.last_elapsed=0.;self.all_jobs={};self.unfinished_reviews=0;self.rounds=[];self.checks=None
 def consume(self,e):
  t=e['type'];tag=e.get('tag',{});key=str(tag.get('worker',e.get('worker','coordinator')));a=self.agents.get(key,self.agents['coordinator']);self.last_elapsed=max(self.last_elapsed,e['elapsed'])
  if t=='request_started':self.active[e['request_id']]=key;a['state']='generating';a['job']=tag.get('job',tag.get('phase',''))
  if t=='request_finished':
   self.active.pop(e['request_id'],None);a['tokens']+=e['completion_tokens'];a['prompt_tokens']+=e['prompt_tokens'];a['requests']+=1;a['errors']+=bool(e.get('error'));a['state']='validating';self.recent.append((e['elapsed'],key,e['completion_tokens']))
  if t=='geography_plan_accepted':a['state']='idle'
  if t=='geography_plan_rejected':a['state']='retrying'
  if t=='detail_assigned':
   a.update(job=e['job'],state='reviewing' if e['review'] else 'assigned');self.jobs[e['job']]='reviewing' if e['review'] else 'working'
  if t=='browser_wait':a['state']='waiting for browser'
  if t=='browser_inspection':a['state']='inspecting'
  if t=='invalid_detail':a['retries']+=1;a['state']='retrying';self.jobs[e['job']]='retrying'
  if t=='unfinished_detail':
   self.jobs[e['job']]='built' if e.get('review') else 'retrying'
   self.unfinished_reviews+=bool(e.get('review'))
  if t=='module_kept':a['state']='idle';self.jobs[e['job']]='reviewed'
  if t=='detail_commit':a['commits']+=1;a['state']='idle';self.jobs[e['job']]='reviewed' if e['review'] else 'built'
  if t=='review_round':self.rounds.append({k:e.get(k) for k in ('iteration','requirements_passed','requirements_total','scores','completion_tokens')});self.checks=[e['requirements_passed'],e['requirements_total']]
  if t=='requirements_checked':self.checks=[e['passed'],e['total']]
  if t in ['review_round','review_converged','review_budget_reserve','base_not_ready','base_released','workspace_reverted','module_quarantined']:self.events.append(dict(elapsed=e['elapsed'],type=t,job='',worker=key,message=f"checks {self.checks[0]}/{self.checks[1]}" if self.checks else ''))
  if t in ['invalid_detail','detail_error','detail_commit','geography_plan_accepted','geography_plan_rejected']:
   self.events.append(dict(elapsed=e['elapsed'],type=t,job=e.get('job',''),worker=key,message=e.get('error','')))
 def refresh(self,elapsed,terminal=False):
  f=self.path/'events.jsonl'
  if f.exists():
   with f.open() as stream:
    stream.seek(self.offset)
    while True:
     pos=stream.tell();line=stream.readline()
     if not line or not line.endswith('\n'):stream.seek(pos);break
     self.consume(json.loads(line))
    self.offset=stream.tell()
  now=time.monotonic();w=self.path/'world.json'
  if w.exists() and (now-self.last_world_read>=3 or terminal):
   self.last_world_read=now;mtime=w.stat().st_mtime_ns
   if mtime!=self.world_mtime:
    world=json.loads(w.read_text());self.total=world.get('task_count',192);self.world_mtime=mtime;self.title=world['title'];self.phase=world['status'];self.built=sum(r.get('detail_done',False) for r in world['regions']);n=world['subdivisions'];self.tiles=[]
    for r in world['regions']:
     u=-1+2*r['i']/n;v=-1+2*r['j']/n
     self.tiles.append(dict(id=r['id'],center=r['center'],corners=[direction(r['face'],x,y) for x,y in [(u,v),(u+2/n,v),(u+2/n,v+2/n),(u,v+2/n)]],built=r.get('detail_done',False),features=len(r['features'])))
  j=self.path/'jobs.json'
  if not self.all_jobs and j.exists():self.all_jobs={x['region']:x['id'] for x in json.loads(j.read_text())}
  window=min(10,max(.001,elapsed));cutoff=elapsed-window
  while self.recent and self.recent[0][0]<cutoff:self.recent.popleft()
  agents=[]
  for key,a in self.agents.items():
   row=dict(a);row['tps']=sum(t for _,k,t in self.recent if k==key)/window if not terminal else 0
   if terminal:row['state']='finished';row['job']=''
   agents.append(row)
  tiles=[dict(t,state=self.jobs.get(self.all_jobs.get(t['id'],''),'built' if t['built'] else 'queued' if t['id'] in self.all_jobs else 'unassigned')) for t in self.tiles]
  return dict(title=self.title,phase=self.phase,built=self.built,total=self.total,elapsed=elapsed,agents=agents,tiles=tiles,
   output_tokens=sum(a['tokens'] for a in agents),prompt_tokens=sum(a['prompt_tokens'] for a in agents),tps=sum(a['tps'] for a in agents),
   unfinished_reviews=self.unfinished_reviews,rounds=self.rounds,requirement_checks=self.checks,active_requests=len(self.active) if not terminal else 0,retries=sum(a['retries'] for a in agents),events=list(self.events),window_seconds=10,
   measurement='Tokens reported on completed requests; rolling 10-second rate, not instantaneous decode speed.')
