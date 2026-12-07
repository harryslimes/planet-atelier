#!/usr/bin/env python3
"""Three-scale local-agent worldbuilding with authored terrain and shared drainage."""
import concurrent.futures,copy,json,math,queue,time
from pathlib import Path
import numpy as np
from run import Team,parser
from run_geography import GeographyTeam,parse_json
from geography import continental_field
from world import atomic_json,locate
from browser import Browser
from performance import RunMonitor
from detail_world import KINDS,Atlas,compile_detail,frame,point,validate_features,distance_to_path

FEATURE={'type':'object','properties':{'name':{'type':'string'},'kind':{'type':'string','enum':KINDS},
 'points':{'type':'array','items':{'type':'array','items':{'type':'number'}}},'width':{'type':'number'},'height':{'type':'number'},
 'biome':{'type':'string','enum':['forest','grassland','desert','tundra','volcanic','wetland']},'connects_to':{'type':'string'}},
 'required':['name','kind','points','width','height','biome','connects_to']}
TOOL={'type':'function','function':{'name':'commit_terrain','description':'Publish eight scoped terrain features after validation. Named shared features link regional work.',
 'parameters':{'type':'object','properties':{'features':{'type':'array','items':FEATURE}},'required':['features']}}}
INSPECT={'type':'function','function':{'name':'inspect_planet','description':'Inspect your local terrain in the WebGL browser before proposing repairs.',
 'parameters':{'type':'object','properties':{}}}}
SYSTEM='''You collaboratively author detailed voxel geography. Use commit_terrain to publish
exactly EIGHT named features with at least FOUR distinct kinds. No prose outside tool calls.
points are [u,v] coordinates in your LOCAL tangent map, each value -1..1. Long ridges,
valleys, cliffs, peninsulas and dunes need 2..5 points forming an elongated path. Round
craters, islands, lakes and beaches need one point. For river, points are 1..3 inland
HEADWATER sources; the harness routes them downhill through a shared drainage network to
the ocean and adds estuary deltas. Do not try to draw a river route yourself.
width is angular half-width .004.. .08 radians. Use varied narrow widths .008.. .025
for local work, .025.. .06 for continental chains. height is positive .002.. .045 of
planet radius; the tool decides uplift/carving. Regional height .006.. .02 is usually
appropriate. Valleys cut, ridges rise, cliffs form asymmetric escarpments, mesas have
flat tops, craters have rims, dunes form ripples, bays cut into coasts, peninsulas extend
land, islands rise from seabed, lakes hold water. Beach edits only color actual shores.
Honor the terrain samples and continent climate. Distribute features around the patch,
not all at its center. Do not copy identical geometry or names. Use the required kinds.
When shared_connections supplies a join_uv, continue that feature with one matching-kind
path endpoint at the exact join_uv and set connects_to to its ID. Other references empty.
Coastal regions need coherent bays, peninsulas, beaches and offshore islands. Inland
regions need connected valleys, ridges, passes, escarpments and contrasting local relief.
During review, call inspect_planet first. Then keep good features and repair visible
problems without erasing the region's variety. Blue is water, gray is rock, white snow.
The goal is geographic structure that becomes interesting when zoomed in, not merely
more noise or more voxel blocks.'''

class DetailTeam(GeographyTeam):
 def progress(self):
  atomic_json(self.out/'world.json',self.world)
  if self.args.publish:
   atomic_json(Path(self.args.publish).parent/'progress.json',dict(title=self.world['title'],status=self.world['status'],
    built=sum(r.get('detail_done',False) for r in self.world['regions']),total=self.args.jobs,requests=len(self.records),workers=self.args.workers,elapsed=time.monotonic()-self.started))
 def make_jobs(self):
  regions=self.world['regions'];p=np.array([r['center'] for r in regions]);signed,which=continental_field(self.world,p)
  # Keep land and coastal tiles; spare budget goes to shores, never the empty deep ocean.
  candidates=sorted(range(len(regions)),key=lambda i:(signed[i]<-.17,abs(signed[i]-.07)))[:self.args.jobs]
  if len(candidates)<self.args.jobs:raise ValueError('Not enough distinct patches for requested jobs')
  inland=sorted([i for i in candidates if signed[i]>.08],key=lambda i:-signed[i])
  watershed=set(inland[::max(1,len(inland)//24)][:24]);jobs=[]
  for i in candidates:
   r=regions[i];coast=signed[i]<.10;c=self.world['geography']['continents'][int(which[i])]
   allowed=['ridge','valley','cliff','mesa','crater','dunes','lake']
   required=['ridge','valley','cliff']
   if coast:allowed=['bay','peninsula','island','beach','cliff','ridge','valley'];required=['bay','beach','peninsula']
   if i in watershed:allowed+=['river'];required=['river','ridge','valley']
   job=dict(id=f'patch-{i:03d}',region=i,level='regional',frame=frame(r['center'],.16),allowed_kinds=allowed,required_kinds=required,
            role='coastal' if coast else 'watershed' if i in watershed else 'inland',continent=c['name'],climate=c['character'])
   jobs.append(job)
  return jobs
 def context(self,job):
  uv=[[u,v] for v in [-.8,0,.8] for u in [-.8,0,.8]];ps=np.array([point(job['frame'],v) for v in uv]);s,_=continental_field(self.world,ps)
  connections=[]
  c=np.array(job['frame']['center']);east=np.array(job['frame']['east']);north=np.array(job['frame']['north'])
  for f in self.macros:
   if f['kind'] not in job['allowed_kinds'] or len(f['path'])<2:continue
   best=None
   for a,b in zip(f['path'],f['path'][1:]):
    for t in np.linspace(0,1,20):
     p=np.array(a)*(1-t)+np.array(b)*t;dot=float(p@c)
     if dot<=0:continue
     u=float(p@east)/dot/job['frame']['span'];v=float(p@north)/dot/job['frame']['span']
     if abs(u)<=.9 and abs(v)<=.9 and (best is None or u*u+v*v<best[0]):best=(u*u+v*v,u,v)
   if best:connections.append(dict(id=f['id'],name=f['name'],kind=f['kind'],biome=f['biome'],join_uv=[round(best[1],3),round(best[2],3)],width=f['width']))
  return dict(job={k:v for k,v in job.items() if k!='frame'},brief=self.world['brief'],
   samples=[dict(uv=v,surface='land' if d>=0 else 'ocean',coast_distance=round(float(d),3)) for v,d in zip(uv,s)],
   shared_connections=connections[:2],repair=getattr(self,'repair_notes',{}).get(job['id'],''))
 def apply(self,job,data):
  features=validate_features(job,data,{f['id'] for f in self.macros})
  if not set(job['required_kinds']).issubset({f['kind'] for f in features}):raise ValueError('Required terrain kinds: '+str(job['required_kinds']))
  if sum(f['kind']=='river' for f in features)>2:raise ValueError('At most two river features per patch')
  for f in features:
   if f['connects_to']:
    shared=next(x for x in self.macros if x['id']==f['connects_to'])
    d,_=distance_to_path(np.array(f['path']),shared['path'])
    if float(d.min())>f['width']+shared['width']+.01:raise ValueError('Referenced feature does not physically connect; use the exact join_uv')
  hints=self.context(job)['shared_connections'] if job['level']=='regional' else []
  if hints and not any(f['connects_to'] for f in features):raise ValueError('Continue one shared_connections feature using its exact join_uv and ID')
  with self.lock:
   r=self.world['regions'][job['region']]
   r['features']=[f for f in r['features'] if f.get('job')!=job['id']]+features
   r.update(note=f"{job['role']} geography on {job['continent']}",detail_done=job['level']=='regional' or r.get('detail_done',False))
   self.progress()
  return features
 def worker(self,worker,tasks,review=False):
  while True:
   try:job=tasks.get_nowait()
   except queue.Empty:return
   self.event(type='detail_assigned',job=job['id'],worker=worker,review=review)
   context=self.context(job);seen=not review;image=None;done=False;feedback=''
   if review:context['existing_features']=[{k:f[k] for k in ['name','kind','points','width','height','biome','connects_to']} for f in self.world['regions'][job['region']]['features'] if f['job']==job['id']]
   for attempt in range(self.args.turns):
    try:
     content=[{'type':'text','text':json.dumps(context)+'\nLatest feedback: '+feedback}]
     if image:content.append({'type':'image_url','image_url':{'url':image}})
     tool=TOOL if seen else INSPECT
     message=self.request([{'role':'system','content':SYSTEM},{'role':'user','content':content}],self.args.tokens,{'phase':'detail-review' if review else job['level'],'worker':worker,'job':job['id'],'attempt':attempt},[tool])
     calls=message.get('tool_calls') or []
     if not calls:raise ValueError('Use the provided tool')
     call=calls[0]
     if call['function']['name']!=tool['function']['name']:raise ValueError('Use '+tool['function']['name'])
     if not seen:
      self.event(type='browser_wait',job=job['id'],worker=worker)
      image=self.browser.inspect(self.review_scene,job['frame']['center'],self.out/f"{self.review_label}-{job['id']}.png",detail=True)
      seen=True;feedback='Actual close-up screenshot attached. Inspect geometry and commit all eight retained/repaired features.'
      self.event(type='browser_inspection',job=job['id'],worker=worker);continue
     data=json.loads(call['function']['arguments']);features=self.apply(job,data);done=True
     self.event(type='detail_commit',job=job['id'],worker=worker,review=review,features=len(features));break
    except (ValueError,TypeError,KeyError) as e:
     if 'call' in locals():context['rejected_proposal']=call.get('function',{}).get('arguments','')
     feedback=str(e);self.event(type='invalid_detail',job=job['id'],worker=worker,error=feedback)
    except Exception as e:
     self.event(type='detail_error',job=job['id'],worker=worker,error=str(e));break
   if not done:self.event(type='unfinished_detail',job=job['id'],review=review)
   tasks.task_done()
 def phase_jobs(self,jobs,review=False):
  tasks=queue.Queue()
  for j in jobs:tasks.put(j)
  with concurrent.futures.ThreadPoolExecutor(max_workers=self.args.workers) as pool:
   futures=[pool.submit(self.worker,w,tasks,review) for w in range(self.args.workers)]
   for f in futures:f.result()
 def review(self,jobs,label):
  self.review_label=label;self.review_scene=self.out/(label+'-scene.json')
  compile_detail(self.world,self.review_scene,radius=self.args.radius)
  self.browser=Browser(self.args.browser_url)
  try:self.phase_jobs(jobs,True)
  finally:self.browser.close();self.browser=None
 def final_inspection(self,artifact,metrics,selected):
  browser=Browser(self.args.browser_url);content=[{'type':'text','text':json.dumps({'brief':self.world['brief'],'measurements':metrics['geography']})+
   '\nInspect whole-planet and close-up WebGL images for a detailed voxel planet. Accept geographically coherent work with varied local detail and broad oceans; mountains, cliffs, craters, lakes and rivers are intentional. Assess visible detail, not uniform colors. Return JSON only: {"approved":true or false,"observations":["visible evidence"],"repair_jobs":["patch-NNN"],"repair_instruction":"specific actionable defect, or empty"}. Do not reject for hypothetical defects; use the images and measurements. The geometric target is three major continents plus small islands, roughly 60-70% ocean, at least ten terrain types and rivers reaching the ocean.'}]
  try:
   for i,c in enumerate(self.world['geography']['continents']):
    img=browser.inspect(artifact,c['center'],self.out/f'global-continent-{i}.png',overview=True);content.append({'type':'image_url','image_url':{'url':img}})
   for j in selected[:3]:
    img=browser.inspect(artifact,j['frame']['center'],self.out/f"close-{j['id']}.png",detail=True);content.append({'type':'image_url','image_url':{'url':img}})
  finally:browser.close()
  review=parse_json(self.request([{'role':'user','content':content}],1600,{'phase':'detail-global-review'}))
  if type(review.get('approved')) is not bool or not isinstance(review.get('observations'),list):raise ValueError('Malformed visual acceptance')
  atomic_json(self.out/'global-review.json',review);return review
 def run(self):
  if self.args.resume:
   self.world=json.loads(Path(self.args.resume).read_text());self.world.pop('voxels',None)
   self.world['continuation_of']=str(Path(self.args.resume).resolve());self.prior_metrics=copy.deepcopy(self.world.get('metrics',{}))
   self.macros=[copy.deepcopy(f) for r in self.world['regions'] for f in r['features'] if f['level']=='continental']
   jobs=json.loads((Path(self.args.resume).parent/'jobs.json').read_text());atomic_json(self.out/'jobs.json',jobs)
   incomplete=[j for j in jobs if not self.world['regions'][j['region']].get('detail_done')]
   if incomplete:self.phase_jobs(incomplete)
   if any(not self.world['regions'][j['region']].get('detail_done') for j in jobs):raise RuntimeError('Resumed detail jobs incomplete; refusing publication')
  else:
   self.world['status']='planning';self.progress();self.plan();self.world['version']=3
   self.macros=[];jobs=[]
   for i,c in enumerate(self.world['geography']['continents']):
    jobs.append(dict(id=f'continental-{i}',region=locate(c['center'],self.world['subdivisions']),level='continental',frame=frame(c['center'],math.tan(c['width']*.95)),
     allowed_kinds=['ridge','valley','river','lake','mesa','crater','cliff'],required_kinds=['ridge','valley','river'],role='continental backbone',continent=c['name'],climate=c['character']))
   self.world['status']='build';self.phase_jobs(jobs)
   self.macros=[copy.deepcopy(f) for r in self.world['regions'] for f in r['features']]
   if len(self.macros)!=24:raise RuntimeError('Continental planning incomplete')
   atomic_json(self.out/'shared-backbones.json',self.macros)
   jobs=self.make_jobs();atomic_json(self.out/'jobs.json',jobs);self.phase_jobs(jobs)
   incomplete=[j for j in jobs if not self.world['regions'][j['region']].get('detail_done')]
   if incomplete:self.phase_jobs(incomplete)
   if any(not self.world['regions'][j['region']].get('detail_done') for j in jobs):raise RuntimeError('Detail jobs incomplete; refusing publication')
  self.world['status']='review';self.progress()
  # Review representative inland, watershed and coastal patches on each continent.
  selected=[]
  for c in self.world['geography']['continents']:
   for role in ['watershed','inland','coastal']:
    candidates=[j for j in jobs if j['continent']==c['name'] and j['role']==role]
    selected+=candidates[::max(1,len(candidates)//3)][:3]
  self.review(selected,'detail-review')
  for attempt in range(3):
   atlas=Atlas(self.world,self.args.atlas_rows).build();self.world['metrics']=self.run_metrics(jobs)
   metrics=compile_detail(self.world,self.out/f'candidate-{attempt}.json',atlas)
   atomic_json(self.out/f'terrain-audit-{attempt}.json',atlas.audit)
   if not metrics['geography']['passed']:raise RuntimeError('Geography/detail checks failed: '+json.dumps(metrics['geography']))
   review=self.final_inspection(self.out/f'candidate-{attempt}.json',metrics,[j for j in selected if j['role']=='watershed'][:1]+[j for j in selected if j['role']=='coastal'][:1]+[j for j in selected if j['role']=='inland'][:1])
   if review['approved']:break
   ids=review.get('repair_jobs',[]);repair=[j for j in jobs if j['id'] in ids][:8]
   if not repair or attempt==2:raise RuntimeError('Global visual acceptance failed; candidate retained')
   self.repair_notes={j['id']:review.get('repair_instruction','Repair the visible defect') for j in repair};self.review(repair,f'repair-{attempt}')
  self.world['status']='complete';self.world['global_review']=review;self.world['metrics']=self.run_metrics(jobs)
  # Reuse accepted geometry, adding final request accounting; no hidden terrain mutation.
  artifact=json.loads((self.out/f'candidate-{attempt}.json').read_text());artifact['status']='complete';artifact['global_review']=review
  artifact['metrics'].update(self.world['metrics']);atomic_json(self.out/'planet.json',artifact)
  self.world['metrics']=artifact['metrics'];self.progress();atomic_json(self.out/'metrics.json',artifact['metrics'])
  if self.args.publish:atomic_json(self.args.publish,artifact)
  print(json.dumps(artifact['metrics'],indent=2),flush=True)
 def run_metrics(self,jobs):
  elapsed=time.monotonic()-self.started;usage=[r.get('response',{}).get('usage',{}) for r in self.records];tokens=sum(u.get('completion_tokens',0) for u in usage)
  result=dict(seconds=elapsed,workers=self.args.workers,requests=len(self.records),completion_tokens=tokens,prompt_tokens=sum(u.get('prompt_tokens',0) for u in usage),
   max_prompt_tokens=max((u.get('prompt_tokens',0) for u in usage),default=0),output_tokens_per_second=tokens/elapsed,
   peak_client_requests=self.peak_active,built_regions=sum(self.world['regions'][j['region']].get('detail_done',False) for j in jobs),total_regions=len(jobs),
   browser_inspections=sum(e['type']=='browser_inspection' for e in self.events),invalid_edits=sum(e['type']=='invalid_detail' for e in self.events),
   request_errors=sum(e['type']=='detail_error' for e in self.events),source='local-model',neighbor_references=sum(bool(f['connects_to']) for r in self.world['regions'] for f in r['features']))
  prior=getattr(self,'prior_metrics',None)
  if prior:
   result['continuation_only']={k:result[k] for k in ['seconds','requests','completion_tokens','prompt_tokens']}
   for k in ['seconds','requests','completion_tokens','prompt_tokens','browser_inspections','invalid_edits','request_errors']:result[k]+=prior.get(k,0)
   result['max_prompt_tokens']=max(result['max_prompt_tokens'],prior.get('max_prompt_tokens',0))
   result['peak_client_requests']=max(result['peak_client_requests'],prior.get('peak_client_requests',0))
   result['output_tokens_per_second']=result['completion_tokens']/result['seconds']
  return result



def main():
 p=parser();p.add_argument('--plan-tokens',type=int,default=4096);p.add_argument('--resume');p.add_argument('--design',default='Three distinct continents: a forest continent, a grassland continent and a desert continent. The next stage will author detailed rivers and mountain systems.');p.add_argument('--jobs',type=int,default=192);p.add_argument('--atlas-rows',type=int,default=512)
 args=p.parse_args()
 if not 128<=args.radius<=256 or not 96<=args.jobs<=240 or not 256<=args.atlas_rows<=1024:raise SystemExit('radius 128..256, jobs 96..240, atlas rows 256..1024')
 team=DetailTeam(args);monitor=RunMonitor(team);error=None
 try:team.run()
 except BaseException as exc:
  error=f'{type(exc).__name__}: {exc}';raise
 finally:
  report=monitor.finish(error)
  if error is None:
   artifact=json.loads((team.out/'planet.json').read_text());artifact['metrics']['performance']=report
   atomic_json(team.out/'planet.json',artifact)
   atomic_json(team.out/'metrics.json',artifact['metrics'])
   if args.publish:
    atomic_json(args.publish,artifact)
    atomic_json(Path(args.publish).parent/'performance.json',report)
    (Path(args.publish).parent/'PERFORMANCE.md').write_text((team.out/'PERFORMANCE.md').read_text())

if __name__=='__main__':main()
