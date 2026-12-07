#!/usr/bin/env python3
"""Open-ended PlanetBench: local models write and revise sandboxed generators."""
import concurrent.futures,copy,hashlib,json,math,queue,re,time
from pathlib import Path
import numpy as np
from run import Team,parser,BudgetExhausted
from run_geography import parse_json
from browser import Browser
from performance import RunMonitor
from generator_engine import execute,artifact,validate_materials,surface_delta,sample_map
from mapimage import render as render_map,png_bytes,data_url
from foundation_contract import SPEC as FOUNDATION_SPEC
from world import atomic_json
from measure import METRICS_DOC,measure,measure_map,structure,evaluate as evaluate_requirements,validate_requirements,summary as measurement_summary

API=FOUNDATION_SPEC+'\n'+'''GENERATOR API (Python + NumPy, no terrain menu):
Coordinates p are NORMALIZED float32 numpy arrays shape (N,3). The nominal planet radius is 1.0, centered at origin; y is north. The voxel resolution is NOT a coordinate radius. ctx["unit_radius"] is 1.0 and ctx["voxel_size"] is one voxel in these units. A generator must leave empty space outside its designed solid. NEVER normalize p without guarding zero length.
base(p,ctx) returns (density, material), both shape (N,). density>0 is solid, density<=0 empty. material contains integer palette indices for ALL points including empty ones.
apply(p,density,material,ctx) returns replacement arrays of the SAME shape; leave other workers' geometry alone outside your own masks. Do not fill arbitrary empty space by accident.
ctx includes seed, brief, constraints, and materials mapping material NAME to index. np, math, foundation and geom are preimported. geom is an alias for the selected foundation implementation; import foundation also works. Optional geom primitives return signed density with positive inside: sphere(p,radius=1,center=(0,0,0)), box(p,half_extents,center=(0,0,0)), capsule(p,a,b,radius), union(a,b), intersection(a,b), subtract(a,b). For example a solid ball has density geom.sphere(p,1.0); the material is a separate integer array. These are general geometry helpers, not required recipes. You may implement arbitrary other mathematics. The module shared contains planner-authored common helpers. You may define arbitrary helper functions in your module and use vectorized math, numpy and standard Python. No filesystem/network/GPU access. No pip installs. Do not print or write files.
Results are compiled into exposed opaque cubic voxels. Material color is RGB 0..255; emission 0..1 is unlit/self-illuminated color, not a light source. Geometry must stay strictly inside the configured execution cube (-extent,+extent)^3. There is no hardcoded planet surface, continents, climate, feature taxonomy or material palette. Implement these yourself. The sampled lattice determines minimum visible detail; target radius is supplied. Avoid point-by-point Python loops, randomness that changes between chunks, mesh libraries and allocating huge arrays. Evaluation uses different chunks and resolutions: formulas must be deterministic functions of coordinates and seed.
Technical limits are not creative goals. Richness means coherent visible geometry at multiple zoom levels, not naming things or adding random noise. Make actual geometry/materials implement the prompt. Layers may carve caves or add separate solids if inside the envelope. No animation or transparency in this renderer.
Relief is geometry: colouring a smooth sphere is not terrain. Mountains, basins, volcanoes and coastlines should change density, not only material.
MAP-FIRST WORKFLOW: before any 3D code the planner paints the planet as map.py defining terrain(d, ctx), where d is an (N,3) array of unit direction vectors. It returns (elevation, material), both shape (N,): elevation in planet radii relative to sea level (negative = under water; land typically 0 to 0.08, high mountains up to ~0.12) and material = palette index of the visible surface (use an ocean=true material wherever elevation < 0). The default base extrudes the map: surface radius 1 + max(elevation, 0), water flat at radius 1. Build natural shapes with geom.perlin/fbm/ridged/warp/worley sampled on d (the sphere) so there are no seams; worley cells suit tectonic plates, ridged noise suits mountain chains, warp makes organic coastlines. The map is rendered and measured in seconds, so iterate on it until it matches the prompt. Worker modules add 3D detail and can call planet_map.terrain(d, ctx) to stay consistent with the agreed map.
'''+METRICS_DOC
PLAN_TOOL={'type':'function','function':{'name':'propose_workspace','description':'Define the shared world generator, reusable helpers, palette and collaborative assignments. Executed and validated in the sandbox before acceptance.','parameters':{'type':'object','properties':{
 'title':{'type':'string'},'brief':{'type':'string'},'design_notes':{'type':'string'},
 'materials':{'type':'array','items':{'type':'object','properties':{'name':{'type':'string'},'color':{'type':'array','items':{'type':'integer'}},'emission':{'type':'number'},'ocean':{'type':'boolean'}},'required':['name','color','emission','ocean']}},
 'shared_source':{'type':'string'},'map_source':{'type':'string','description':'map.py defining terrain(d, ctx) -> (elevation, material); see MAP-FIRST WORKFLOW. Rendered and measured before workers start.'},'base_source':{'type':'string','description':'Optional. Omit to extrude the map (recommended).'},'requirements':{'type':'array','description':'Measurable assertions translating the USER PROMPT into checks over the MEASUREMENT API. stage=base must hold for the broad base before workers start; stage=final must hold for the finished planet. They are fixed once accepted.','items':{'type':'object','properties':{'requirement':{'type':'string'},'metric':{'type':'string'},'op':{'type':'string','enum':['==','!=','>=','<=','>','<','between']},'value':{},'stage':{'type':'string','enum':['base','final']}},'required':['requirement','metric','op','value','stage']}},'tasks':{'type':'array','items':{'type':'object','properties':{'name':{'type':'string'},'instructions':{'type':'string'},'center':{'type':'array','items':{'type':'number'}}},'required':['name','instructions','center']}}},'required':['title','brief','design_notes','materials','shared_source','map_source','requirements','tasks']}}}
READ_TOOL={'type':'function','function':{'name':'read_peer_module','description':'Read a published teammate module to coordinate or reuse its techniques. IDs come from all_assignments.','parameters':{'type':'object','properties':{'module_id':{'type':'string'}},'required':['module_id']}}}
MATERIAL_TOOL={'type':'function','function':{'name':'define_material','description':'Add a new named material to the shared palette. Existing entries cannot be changed; indices remain stable.','parameters':{'type':'object','properties':{'name':{'type':'string'},'color':{'type':'array','items':{'type':'integer'}},'emission':{'type':'number'},'ocean':{'type':'boolean'}},'required':['name','color','emission','ocean']}}}
INSPECT_TOOL={'type':'function','function':{'name':'inspect_workspace','description':'Compile the currently committed workspace and inspect it in WebGL. Returns a real screenshot. This uses generator/browser time from the run budget.','parameters':{'type':'object','properties':{'detail':{'type':'boolean'}},'required':['detail']}}}
CODE_TOOL={'type':'function','function':{'name':'write_generator','description':'Create or replace your Python module implementing apply(p,density,material,ctx). Include reusable helpers in the same module. It will execute in the sandbox; errors are returned for revision.','parameters':{'type':'object','properties':{'source':{'type':'string'},'description':{'type':'string'}},'required':['source','description']}}}

FOUNDATION_TOOL={'type':'function','function':{'name':'write_foundation','description':'Implement the complete foundation v1 interface. The source runs in the sandbox and must pass the public mathematical contract checks.','parameters':{'type':'object','properties':{'source':{'type':'string'},'description':{'type':'string'}},'required':['source','description']}}}
BASE_REVIEW_TOOL={'type':'function','function':{'name':'review_base','description':'Decide whether the broad base world is ready for parallel workers after inspecting actual renders and measurements.','parameters':{'type':'object','properties':{'ready':{'type':'boolean'},'evidence':{'type':'string'},'repair_instruction':{'type':'string'}},'required':['ready','evidence','repair_instruction']}}}
MEASURE_TOOL={'type':'function','function':{'name':'measure_module','description':'Dry-run a complete proposed apply module and measure exposed voxel changes against the current workspace. Does not commit. Helps detect ineffective carving and absent materials.','parameters':{'type':'object','properties':{'source':{'type':'string'}},'required':['source']}}}

KEEP_TOOL={'type':'function','function':{'name':'keep_module','description':'During review, keep your committed module unchanged because it already does its job well. Give concrete visual or measured evidence.','parameters':{'type':'object','properties':{'reason':{'type':'string'}},'required':['reason']}}}

MAP_BASE='''def base(p,ctx):
    """Default base: extrude the agreed map. Water surfaces are flat at radius 1."""
    r=np.linalg.norm(p,axis=1);e,m=planet_map.terrain(geom.direction(p),ctx)
    return (1.0+np.maximum(np.asarray(e,dtype=float),0.0))-r,np.asarray(m).astype(int)
'''
REVISE_MAP_TOOL={'type':'function','function':{'name':'revise_map','description':'Replace map.py with a revised complete source. It is re-rendered and re-measured immediately.','parameters':{'type':'object','properties':{'map_source':{'type':'string'},'change':{'type':'string'}},'required':['map_source','change']}}}
ACCEPT_MAP_TOOL={'type':'function','function':{'name':'accept_map','description':'Accept the current map as the shared plan for the team. Refused while base-stage requirement checks fail.','parameters':{'type':'object','properties':{'reason':{'type':'string'}},'required':['reason']}}}

SHARED_TOOL={'type':'function','function':{'name':'write_shared_generator','description':'Repair the global base and shared helpers after visual review. Preserve interfaces used by existing modules. The combined workspace must pass sandbox execution before the change is accepted.','parameters':{'type':'object','properties':{'base_source':{'type':'string'},'shared_source':{'type':'string'},'map_source':{'type':'string','description':'Optional revised map.py'},'description':{'type':'string'}},'required':['base_source','shared_source','description']}}}
LIBRARY_TOOL={'type':'function','function':{'name':'read_library_source','description':'Read a page of a prior toolkit source. Offsets and lengths are characters. Request only the code you want to reuse; the response includes the next offset. Only the most recently read page is retained in your next context.','parameters':{'type':'object','properties':{'name':{'type':'string'},'offset':{'type':'integer','minimum':0},'length':{'type':'integer','minimum':1,'maximum':12000}},'required':['name','offset','length']}}}

POLISH_NOTE='Opportunistic polish while teammates finish their assignments: improve visible detail and relief within your assignment. The change must be visible and must not break passing requirement checks; otherwise it is discarded.'

class PolishTracker:
 """Lets idle workers improve modules whose required job this phase is done, only while required jobs remain."""
 def __init__(self,jobs,modules,lock):
  self.lock=lock;self.modules=modules;self.pending={j['id'] for j in jobs};self.jobs={j['id']:j for j in jobs};self.active=set();self.polished={}
 def start(self,job):
  with self.lock:self.active.add(job['id'])
 def polish_job(self):
  with self.lock:
   if not self.pending:return None
   ready=[i for i,j in self.jobs.items() if i not in self.pending and i not in self.active and i+'.py' in self.modules and self.polished.get(i,0)<2]
   if not ready:return None
   pick=min(ready,key=lambda i:self.polished.get(i,0));self.active.add(pick);self.polished[pick]=self.polished.get(pick,0)+1
   return self.jobs[pick]
 def finish(self,job,polish):
  with self.lock:
   self.active.discard(job['id'])
   if not polish:self.pending.discard(job['id'])

def harness_version():
 """Git commit of the harness plus a hash of uncommitted planet/ changes, so runs are traceable."""
 import subprocess
 root=Path(__file__).resolve().parents[1]
 def git(*a):
  try:return subprocess.run(['git',*a],cwd=root,capture_output=True,text=True,timeout=10).stdout.strip()
  except (OSError,subprocess.SubprocessError):return ''
 diff=git('diff','HEAD','--','planet');untracked=git('ls-files','--others','--exclude-standard','planet')
 files=sorted(p for p in Path(__file__).parent.glob('*') if p.suffix in ('.py','.cjs') and p.is_file())
 return dict(commit=git('rev-parse','--verify','--quiet','HEAD') or None,dirty=bool(diff or untracked),source_sha256=hashlib.sha256(b''.join(f.name.encode()+f.read_bytes() for f in files)).hexdigest())

def library_page(sources,name,offset,length):
 if type(offset)!=int or type(length)!=int or offset<0 or not 1<=length<=12000:raise ValueError('Use a nonnegative character offset and length 1..12000')
 entry=next((s for s in sources if s['name']==name),None)
 if entry is None:raise ValueError('Unknown library source')
 source=entry['source']
 if offset>len(source):raise ValueError('Offset exceeds source length')
 end=min(offset+length,len(source))
 return dict(name=name,offset=offset,total_characters=len(source),source=source[offset:end],next_offset=end if end<len(source) else None)

def tool_result(message,result):
 call=message['tool_calls'][0]
 return [{'role':'assistant','content':message.get('content'),'tool_calls':[call]},{'role':'tool','tool_call_id':call['id'],'content':json.dumps(result)}]

def call_arguments(message,name):
 calls=message.get('tool_calls') or []
 if not calls or calls[0]['function']['name']!=name:raise ValueError('Call '+name+' with its structured arguments')
 return json.loads(calls[0]['function']['arguments'])

class Workshop(Team):
 def __init__(self,args):
  super().__init__(args);self.sources={};self.modules={};self.jobs=[];self.materials=[];self.compile_seconds=0.;self.constraints=json.loads(args.constraints);self.world.update(version=4,benchmark_mode='open-workspace',task_count=0,user_prompt=args.design,constraints=self.constraints)
  self.library=[];self.library_materials=[];self.library_origin=None;self.foundation_info=None;self.module_effects={}
  self.soft_deadline=self.budget.deadline-args.reserve_seconds
  self.quarantined={};self.last_shared_description=None;self.round_snapshots=[];self.map_url=None
  self.commit_lock=__import__('threading').Lock()
  self.harness=harness_version();atomic_json(self.out/'harness.json',self.harness)
  self.requirements=[];self.requirement_status=[];self.last_measurement=None;self.last_voxels=None;self.rounds=[]
  if args.library:
   library=json.loads(Path(args.library).read_text())
   if library.get('schema')!='planetbench-toolkit-1':raise ValueError('Unsupported toolkit manifest')
   self.library=library.get('sources',[]);self.library_materials=library.get('materials',[])
   self.library_origin={k:library.get(k) for k in ('origin','model','seed','creation_metrics','parents')}
   for entry in self.library:
    if not isinstance(entry.get('name'),str) or not isinstance(entry.get('source'),str):raise ValueError('Malformed library source')
   atomic_json(self.out/'inherited-toolkit.json',library)
 def prepare_foundation(self):
  mode=self.args.foundation;feedback='';history=[];phase_start=time.monotonic()
  inherited=next((entry for entry in self.library if entry['name']=='foundation.py'),None)
  if mode=='inherited' and inherited is None:raise ValueError('Inherited foundation requires a toolkit containing foundation.py')
  for attempt in range(self.args.turns if mode=='agent' else 1):
   message=None
   if mode=='provided':source=Path(__file__).with_name('foundation.py').read_text()
   elif mode=='inherited':source=inherited['source']
   else:
    message=self.request([{'role':'system','content':FOUNDATION_SPEC},{'role':'user','content':json.dumps(dict(instruction='Implement a reusable mathematical foundation, not a planet. Meet the specified API. You may add generic helpers. Tests are public and mathematical compatibility is required.',contract_tests=Path(__file__).with_name('foundation_contract.py').read_text(),feedback=feedback))}]+history,self.args.plan_tokens,{'phase':'foundation-build','attempt':attempt},[FOUNDATION_TOOL])
    try:source=call_arguments(message,'write_foundation')['source']
    except (ValueError,KeyError,TypeError) as e:feedback=str(e);continue
   try:
    # The fixture only exercises the execution boundary. It is not the run's world.
    fixture={'foundation.py':source,'shared.py':'','base.py':'def base(p,ctx):\n return foundation.sphere(p,.8), np.zeros(len(p),dtype=int)'}
    started=time.monotonic()
    try:execute(fixture,[dict(name='probe',color=[128,128,128])],12,{},timeout=min(self.args.generator_timeout,max(.1,self.budget.deadline-started)))
    finally:self.compile_seconds+=time.monotonic()-started
    self.sources['foundation.py']=source
    self.foundation_info=dict(api='planetbench-foundation-1',mode=mode,sha256=hashlib.sha256(source.encode()).hexdigest(),contract_passed=True,creation_cost=dict(wall_seconds=time.monotonic()-phase_start,completion_tokens=sum(r.get('response',{}).get('usage',{}).get('completion_tokens',0) for r in self.records if r['tag'].get('phase')=='foundation-build')),origin=self.library_origin if mode=='inherited' else 'provided' if mode=='provided' else str(self.out))
    atomic_json(self.out/'foundation.json',self.foundation_info);self.save_sources();self.event(type='foundation_accepted',mode=mode,attempt=attempt);return
   except (ValueError,TypeError,KeyError,SyntaxError) as e:
    feedback=str(e);self.event(type='foundation_rejected',mode=mode,attempt=attempt,error=feedback)
    if message and message.get('tool_calls'):history=tool_result(message,dict(error=feedback))
  raise RuntimeError('Foundation did not pass its compatibility gate: '+feedback)
 def base_checkpoint(self):
  selected=[dict(id=f'base-view-{i}',center=[v/math.sqrt(3) for v in c]) for i,c in enumerate([(1,1,1),(-1,1,-1),(1,-1,-1),(-1,-1,1)])]
  attempts=[]
  for attempt in range(self.args.base_attempts):
   try:scene=self.preview(f'base-check-{attempt}',48)
   except ValueError as e:
    # Finer lattices sample geometry the planner's radius-24 validation missed; treat as repairable.
    review=dict(ready=False,evidence='Base failed to compile at radius 48',repair_instruction='The base/shared code fails at voxel radius 48 (finer than the radius-24 check at planning): '+str(e)[-2500:])
    atomic_json(self.out/f'base-readiness-{attempt}.json',review);self.event(type='base_not_ready',attempt=attempt,review=review)
    if attempt+1<self.args.base_attempts:self.repair_shared(dict(review,previous_repair_attempts=attempts),[]);attempts.append(dict(attempt=attempt,change=self.last_shared_description))
    continue
   views=self.inspect(scene,selected,f'base-check-{attempt}')
   m,results=self.check(self.last_voxels,48);base_results=[r for r in results if r['stage']=='base'];failed=[r for r in base_results if not r['passed']]
   self.event(type='requirements_checked',stage='base',attempt=attempt,passed=sum(r['passed'] for r in results),total=len(results),base_failed=len(failed))
   if failed:
    # Measured failures gate release without spending a model review on them.
    review=dict(ready=False,evidence='Base-stage requirement checks failed on the compiled base',failed_requirements=failed,measurements=measurement_summary(m),
     repair_instruction='Repair base.py/shared.py so these base-stage requirements pass (actual values shown): '+json.dumps(failed))
   else:
    content=[{'type':'text','text':json.dumps(dict(user_prompt=self.args.design,base_source=self.sources['base.py'],shared_source=self.sources['shared.py'],measurements=measurement_summary(m),requirement_checks=results))+'\nAll base-stage requirement checks pass. Inspect the broad base before parallel work begins. Are the planned large regions present at sensible scales, with real relief in the density field, and does the base use a continuous signed distance field in radius units (not binary occupancy)? Fine detail belongs to workers and is not required yet. Final-stage checks may still fail; workers will address them. Use review_base. This is a model readiness judgment, not a quality certification.'}]
    content += [{'type':'image_url','image_url':{'url':v[0]}} for v in views.values()]
    message=self.request([{'role':'system','content':API},{'role':'user','content':content}],self.args.tokens,{'phase':'base-checkpoint','attempt':attempt},[BASE_REVIEW_TOOL])
    try:review=call_arguments(message,'review_base')
    except (ValueError,KeyError,TypeError) as e:review=dict(ready=False,repair_instruction=str(e))
   atomic_json(self.out/f'base-readiness-{attempt}.json',review)
   if review.get('ready') is True:self.event(type='base_released',attempt=attempt);return
   self.event(type='base_not_ready',attempt=attempt,review={k:v for k,v in review.items() if k!='measurements'})
   if attempts:attempts[-1]['result']=dict(failed=[(r['requirement'],r['actual'],r['op'],r['value']) for r in failed],landmasses=m['landmasses']['largest'])
   if attempt+1<self.args.base_attempts:
    self.repair_shared(dict(review,previous_repair_attempts=attempts),[v[0] for v in views.values()])
    attempts.append(dict(attempt=attempt,change=self.last_shared_description))
  raise RuntimeError('Base world did not pass the pre-worker readiness checkpoint')
 def stop_requested(self):return (self.out/'STOP').exists()
 def winding_down(self):
  """True once the time reserve is reached or the user asked to stop: finish current work, start nothing new."""
  return time.monotonic()>self.soft_deadline or self.stop_requested()
 def check(self,voxels,radius,stage=None,record=True):
  m=measure(voxels,self.materials,radius);results=evaluate_requirements(self.requirements,m,stage)
  if record:
   with self.lock:self.last_measurement=m;self.requirement_status=results
  return m,results
 def progress(self):
  atomic_json(self.out/'world.json',self.world)
  if self.args.publish:atomic_json(Path(self.args.publish).parent/'progress.json',dict(title=self.world['title'],status=self.world['status'],built=len(self.modules),total=len(self.jobs),requests=len(self.records),workers=self.args.workers,elapsed=time.monotonic()-self.started))
 def context(self):return dict(seed=self.args.seed,brief=self.args.design,constraints=self.constraints,unit_radius=1.0,voxel_size=1/self.args.radius)
 def render_sources(self,sources,radius,max_voxels=2000000,stats=False,parallel=1,timeout=None):
  t=time.monotonic();remaining=self.budget.deadline-t
  if remaining<=0:raise BudgetExhausted('Run time budget exhausted')
  try:return execute(sources,self.materials,radius,self.context(),extent=self.args.extent,max_voxels=max_voxels,timeout=min(timeout or self.args.generator_timeout,remaining),stats=stats,parallel=parallel)
  finally:
   with self.lock:self.compile_seconds+=time.monotonic()-t
 def plan(self):
  feedback='';previous=None;history=[];attempt=0;reads=0
  while attempt<self.args.turns:
   prompt=dict(user_prompt=self.args.design,optional_constraints=self.constraints,voxel_resolution_radius=self.args.radius,coordinate_unit_radius=1.0,execution_extent=self.args.extent,concurrent_workers=self.args.workers,max_assignments=self.args.max_tasks,
    instruction='Invent a coherent world meeting the user prompt. Unspecified geography is YOUR choice. Choose a manageable number of substantial collaborative assignments, up to max_assignments; balance their workload. First paint the whole planet in map_source (see MAP-FIRST WORKFLOW); you will see it rendered and measured and can revise it before workers start. Put common coordinate/climate/region helpers in shared_source, so modules can join coherently. Each task must specify precise spatial masks or shared helper functions and how it connects with others. Do not delegate the entire world to one worker. Use a varied palette appropriate to the prompt and set ocean=true ONLY for ocean/sea surface materials. All visual concepts must be realizable in code, not descriptions alone. Workers can create arbitrary new geometry with your agreed palette. Their helpers will be reusable in future runs. No mandatory continent count, water percentage, climate, number of features or kinds. Translate every concrete element of the USER PROMPT into requirements over the MEASUREMENT API (e.g. requested landmass counts, visible materials, terrain relief); mark the ones your base must already satisfy stage=base. Check the geometry of your own masks: overlapping regions merge into one landmass. Requirements are fixed after acceptance and gate the run, so make them faithful to the prompt, neither trivial nor stricter than asked.',feedback=feedback,previous_proposal=previous,foundation=self.foundation_info,reference_toolkit=dict(sources=[dict(name=e['name'],characters=len(e['source']),sha256=hashlib.sha256(e['source'].encode()).hexdigest()) for e in self.library],materials=self.library_materials,origin=self.library_origin),library_reads_remaining=self.args.library_reads-reads)
   available_tools=[PLAN_TOOL]+([LIBRARY_TOOL] if self.library and reads<self.args.library_reads else [])
   message=self.request([{'role':'system','content':API},{'role':'user','content':json.dumps(prompt)}]+history,self.args.plan_tokens,{'phase':'workspace-plan','attempt':attempt},available_tools,thinking=self.planner_thinking())
   if message.get('tool_calls') and message['tool_calls'][0]['function']['name']=='read_library_source' and reads<self.args.library_reads:
    reads+=1
    try:result=library_page(self.library,**call_arguments(message,'read_library_source'))
    except (ValueError,TypeError,KeyError) as e:result=dict(error=str(e))
    history=tool_result(message,result);self.event(type='library_source_read',result={k:v for k,v in result.items() if k!='source'});continue
   attempt+=1
   try:
    data=call_arguments(message,'propose_workspace');previous=data;self.materials=validate_materials(data['materials']);self.requirements=validate_requirements(data['requirements'])
    names={m['name'] for m in self.materials}
    for r in self.requirements:
     parts=r['metric'].split('.');material=parts[1] if parts[0] in ('surface_fraction','material_elevation','material_patches') and len(parts)>1 else parts[2] if parts[0]=='latitude_bands' and len(parts)>2 else None
     if material is not None and material not in names:raise ValueError('Requirement metric '+r['metric']+' names a material not in your palette')
    if not isinstance(data['tasks'],list) or not 1<=len(data['tasks'])<=min(self.args.max_tasks,len(self.world['regions'])):raise ValueError('Invalid task count')
    for task in data['tasks']:
     c=np.asarray(task['center'],float)
     if c.shape!=(3,) or not np.isfinite(c).all():raise ValueError('Task camera center must be a finite 3D vector')
     task['global_assignment']=bool(np.linalg.norm(c)<.01)
     task['center']=(c/np.linalg.norm(c)).tolist() if not task['global_assignment'] else [0.,0.,1.]
    if not isinstance(data.get('map_source'),str) or not data['map_source'].strip():raise ValueError('Provide map_source defining terrain(d, ctx)')
    data['map_source']=self.refine_map([{'role':'system','content':API},{'role':'user','content':json.dumps(prompt)}],message,data)
    self.sources={**self.sources,'map.py':data['map_source'],'base.py':data.get('base_source') or MAP_BASE,'shared.py':data['shared_source']};voxels=self.render_sources(self.sources,24,100000)
    self.world.update(title=data['title'],brief=data['brief'],design_notes=data['design_notes'],task_count=len(data['tasks']))
    # Task bookkeeping is independent of the actual geometric masks authored by the planner.
    available=set(range(len(self.world['regions'])))
    for i,task in enumerate(data['tasks']):
     rid=max(available,key=lambda k:np.dot(self.world['regions'][k]['center'],task['center']));available.remove(rid)
     self.jobs.append(dict(task,id=f'module-{i:03d}',region=rid,level='generated'))
    atomic_json(self.out/'plan.json',data);atomic_json(self.out/'jobs.json',self.jobs);self.save_sources();self.event(type='geography_plan_accepted',attempt=attempt);return
   except (ValueError,TypeError,KeyError,SyntaxError) as e:
    feedback=str(e);self.event(type='geography_plan_rejected',attempt=attempt,error=feedback)
    # Return the error against the model's own call so it revises rather than regenerating the same proposal.
    if message.get('tool_calls'):history=tool_result(message,dict(status='error',error=feedback[-4000:],instruction='Your proposal was rejected. Fix the cause of this error and call propose_workspace again with the corrected complete proposal.'));previous=None
  raise RuntimeError('Planner did not produce executable geometry within its attempt budget')
 def planner_thinking(self):
  """Planning is a few high-leverage calls; reasoning there can be enabled independently of the workers."""
  return self.args.thinking or self.args.planner_thinking
 def refine_map(self,prefix,call,data):
  """Planner iterates on the painted map with fast renders and measurements, then accepts it."""
  source=data['map_source'];log=[];result=dict(status='ok',note='Workspace proposal validated. Your map is rendered and measured below.');extra='';last_render=None
  for attempt in range(self.args.map_attempts):
   sources={**self.sources,'shared.py':data['shared_source'],'map.py':source};images=[];error=None;results=[];meas=None
   t=time.monotonic()
   try:
    e,m=sample_map(sources,self.materials,self.context(),rows=96,timeout=min(self.args.generator_timeout,max(1,self.budget.deadline-t)))
    meas=measure_map(e,m,self.materials);results=evaluate_requirements(self.requirements,meas)
    render_key=hashlib.sha256(e.tobytes()+m.tobytes()).hexdigest()
    if render_key==last_render:extra+='Your revision produced exactly the same map as before: the change did not affect elevation or materials. Rethink which part of terrain() controls the failing measurements. '
    last_render=render_key
    png=png_bytes(render_map(e,m,self.materials));(self.out/f'map-{attempt}.png').write_bytes(png);(self.out/'map.png').write_bytes(png)
    if self.args.publish:Path(self.args.publish).parent.mkdir(parents=True,exist_ok=True);(Path(self.args.publish).parent/'map.png').write_bytes(png)
    self.map_url='data:image/png;base64,'+__import__('base64').b64encode(png).decode();images.append(self.map_url)
    voxels=execute({**sources,'base.py':data.get('base_source') or MAP_BASE},self.materials,48,self.context(),extent=self.args.extent,max_voxels=200000,timeout=min(self.args.generator_timeout,max(1,self.budget.deadline-t)),parallel=self.args.compile_workers)
    path=self.out/f'map-globe-{attempt}.json';atomic_json(path,artifact(self.world,voxels,self.materials,48,self.constraints))
    images+=[v[0] for v in self.inspect(path,[dict(id='north',center=[.45,.6,.66]),dict(id='south',center=[-.45,-.55,-.7])],f'map-{attempt}').values()]
   except ValueError as ex:error=str(ex)[-3000:]
   finally:
    with self.lock:self.compile_seconds+=time.monotonic()-t
   base_failed=[r for r in results if r['stage']=='base' and not r['passed']]
   self.event(type='map_drawn',attempt=attempt,passed=sum(r['passed'] for r in results),total=len(results),base_failed=len(base_failed),error=error[-300:] if error else None)
   text=dict(map_attempt=attempt,attempts_left=self.args.map_attempts-attempt-1,error=error,measurements=measurement_summary(meas) if meas else None,
    landmasses=meas['landmasses']['largest'] if meas else None,requirement_checks=results,previous_attempts=log[-4:])
   note=('Images: 1) equirectangular map, north up, longitude -180 at left, grid every 30 degrees; 2-3) the extruded globe in the WebGL viewer. ' if images else '')+extra+    'Compare against the USER PROMPT. Call revise_map with a complete improved map.py, or accept_map once the map matches the prompt and every base-stage check passes.'
   content=[{'type':'text','text':json.dumps(text)+'\n'+note}]+[{'type':'image_url','image_url':{'url':u}} for u in images]
   reply=self.request(prefix+tool_result(call,result)+[{'role':'user','content':content}],self.args.plan_tokens,{'phase':'map','attempt':attempt},[REVISE_MAP_TOOL,ACCEPT_MAP_TOOL],thinking=self.planner_thinking())
   log.append(dict(attempt=attempt,error=bool(error),failed=[r['requirement'] for r in results if not r['passed']],landmasses=meas['landmasses']['major_count'] if meas else None,land_fraction=round(meas['land_fraction'],3) if meas else None))
   calls=reply.get('tool_calls') or [];name=calls[0]['function']['name'] if calls else '';extra=''
   if name=='accept_map':
    if error or base_failed:call=reply;result=dict(status='refused',error='Cannot accept: '+(error and 'the map fails to run' or 'base-stage checks fail: '+'; '.join(r['requirement'] for r in base_failed)));continue
    self.event(type='map_accepted',attempt=attempt);return source
   if name=='revise_map':
    try:source=call_arguments(reply,'revise_map')['map_source'];call=reply;result=dict(status='ok',note='Revised map rendered below.');continue
    except (ValueError,KeyError,TypeError) as ex:call=reply;result=dict(status='error',error=str(ex));continue
   extra='Your last reply did not call revise_map or accept_map. '
  self.event(type='map_attempts_exhausted',base_failed=len(base_failed));return source
 def save_sources(self):
  workspace=self.out/'workspace';workspace.mkdir(exist_ok=True)
  for name,source in {**self.sources,**self.modules}.items():(workspace/name).write_text(source)
 def worker(self,worker,tasks,review=False,images=None,notes='',tracker=None):
  while True:
   if self.winding_down():return
   polish=False
   try:job=tasks.get_nowait()
   except queue.Empty:
    job=tracker.polish_job() if tracker else None;polish=True
    if job is None:return
   if tracker and not polish:tracker.start(job)
   self.event(type='detail_assigned',job=job['id'],worker=worker,review=review or polish,polish=polish);feedback='';previous=None;peer_sources={};history=[]
   job_notes=POLISH_NOTE if polish else notes
   for attempt in range(1 if polish else self.args.turns):
    if self.winding_down():break  # keep the reserve for final compile and review
    try:
     with self.lock:snapshot={**self.sources,**self.modules};own=self.modules.get(job['id']+'.py');interfaces=[dict(id=j['id'],name=j['name'],instructions=j['instructions']) for j in self.jobs]
     context=dict(user_prompt=self.args.design,optional_constraints=self.constraints,assignment=job,all_assignments=interfaces,shared_source=self.sources['shared.py'],map_source=self.sources.get('map.py'),base_source=self.sources['base.py'],materials=self.materials,existing_source=own,rejected_source=previous,peer_sources=peer_sources,feedback=feedback,review_notes=job_notes.get(job['id'],'') if isinstance(job_notes,dict) else job_notes,extent=self.args.extent,voxel_resolution_radius=self.args.radius,coordinate_unit_radius=1.0,last_module_effect=self.module_effects.get(job['id']),quarantined=self.quarantined.get(job['id']) and dict(error=self.quarantined[job['id']]['error'],radius=self.quarantined[job['id']]['radius'],source=self.quarantined[job['id']]['source'],note='Your committed module crashed when the assembled planet was rendered at this finer resolution and was removed. Fix it; small features are only sampled at finer lattices.'),requirement_status=self.requirement_status,measurements=measurement_summary(self.last_measurement) if self.last_measurement else None)
     content=[{'type':'text','text':json.dumps(context)+'\nImplement your assignment with substantial, coherent visible detail, including real relief in the density field where appropriate. Help make failing requirement checks pass where they concern your assignment. Return a complete apply module. Do not change shared interfaces. Preserve correct existing work during review. Commits with no visible effect, or that break passing requirement checks, are rejected; use measure_module to check first. If reviewing and your committed module already works well, call keep_module instead of resubmitting it.'}]
     if self.map_url:content.append({'type':'image_url','image_url':{'url':self.map_url}})  # the agreed map, north up, longitude -180 at left
     if images:
      for img in images.get(job['id'],[]):content.append({'type':'image_url','image_url':{'url':img}})
     message=self.request([{'role':'system','content':API},{'role':'user','content':content}]+history,self.args.tokens,{'phase':'code-review' if review else 'code-build','worker':worker,'job':job['id'],'attempt':attempt},[CODE_TOOL,READ_TOOL,MATERIAL_TOOL,INSPECT_TOOL,MEASURE_TOOL]+([KEEP_TOOL] if own is not None and (review or polish) else []))
     def remember(result):
      calls=message.get('tool_calls') or []
      if calls:history[:]=[{'role':'assistant','content':message.get('content'),'tool_calls':[calls[0]]},{'role':'tool','tool_call_id':calls[0]['id'],'content':json.dumps(result)}]
     tool_name=message.get('tool_calls',[{'function':{'name':''}}])[0]['function']['name'] if message.get('tool_calls') else ''
     if tool_name=='measure_module':
      source=call_arguments(message,'measure_module')['source'];before=self.render_sources(snapshot,24,100000);after,point_stats=self.render_sources({**snapshot,job['id']+'.py':source},24,100000,stats=True)
      result=dict(surface_delta(before,after,self.materials,24),sampled_point_changes=point_stats.get(job['id']+'.py',{}));self.module_effects[job['id']]=result;result=dict(result,requirements_after=self.check(after,24,record=False)[1]);remember(result);self.event(type='module_measured',worker=worker,job=job['id'],result=result);continue
     if tool_name=='keep_module' and own is not None and (review or polish):
      reason=call_arguments(message,'keep_module')['reason'];self.event(type='module_kept',job=job['id'],worker=worker,polish=polish,reason=reason[:300]);break
     if tool_name=='define_material':
      material=call_arguments(message,'define_material');validate_materials([material])
      with self.lock:
       found=next((m for m in self.materials if m['name']==material['name']),None)
       if found and found!=material:raise ValueError('Material name already exists with different properties; choose a new name')
       if not found:validate_materials(self.materials+[material]);self.materials.append(material)
       feedback='Material available at stable index '+str(next(i for i,m in enumerate(self.materials) if m['name']==material['name']))
      self.event(type='material_defined',worker=worker,job=job['id'],material=material);remember({'status':'ok','material':material,'result':feedback});continue
     if tool_name=='inspect_workspace':
      request=call_arguments(message,'inspect_workspace');path=self.out/f'inspect-{worker}-{len(self.records)}.json'
      sample=self.render_sources(snapshot,48,200000);atomic_json(path,artifact(self.world,sample,self.materials,48,self.constraints));browser=Browser(self.args.browser_url)
      try:img=browser.inspect(path,job['center'],path.with_suffix('.png'),overview=not request['detail'],detail=request['detail'])
      finally:browser.close()
      if images is None:images={}
      images[job['id']]=[img];feedback='Actual current WebGL screenshot attached; evaluate and improve your implementation.';self.event(type='browser_inspection',worker=worker,job=job['id']);remember({'status':'ok','result':feedback});continue
     if message.get('tool_calls') and message['tool_calls'][0]['function']['name']=='read_peer_module':
      peer=call_arguments(message,'read_peer_module')['module_id']
      peer_sources[peer]=snapshot.get(peer+'.py','Not yet published. Coordinate through the shared plan and helpers.');feedback='Peer source was returned successfully and is available in peer_sources. Use it to implement your module; do not reread the same unchanged source.';self.event(type='peer_module_read',worker=worker,job=job['id'],peer=peer);remember({'status':'ok','module_id':peer,'source':peer_sources[peer]});continue
     data=call_arguments(message,'write_generator');previous=data['source'];before=self.render_sources(snapshot,24,100000);snapshot[job['id']+'.py']=previous
     after,point_stats=self.render_sources(snapshot,24,100000,stats=True);effect=surface_delta(before,after,self.materials,24);mine=point_stats.get(job['id']+'.py',{})
     effect=dict(effect,sampled_point_changes=mine)
     if not (effect['added'] or effect['removed'] or effect['recolored']):
      # Fine detail can vanish at radius 24; confirm at a finer lattice before rejecting.
      finer=surface_delta(self.render_sources({k:v for k,v in snapshot.items() if k!=job['id']+'.py'} if own is None else {**snapshot,job['id']+'.py':own},48,400000),self.render_sources(snapshot,48,400000),self.materials,48)
      if not (finer['added'] or finer['removed'] or finer['recolored']):
       flips=mine.get('sign_flips_to_solid',0)+mine.get('sign_flips_to_empty',0)
       hint=('Your revision renders identically to your currently committed version; sampled-point diagnostics describe the whole module relative to its input, not this revision. Make a visible change.' if own is not None else
        'Your density edits never crossed zero: raising already-solid (density>0) points or lowering empty ones does not move the surface. To raise terrain, make points just outside the surface solid, attached to it; to carve, make surface points empty.' if mine.get('points_density_changed') and not flips else
        'Your solid/empty changes are buried inside or hidden beneath other geometry, or overwritten by later modules (applied in ID order).' if flips else
        'Your material changes are on interior or hidden points, or later modules overwrite them; target exposed surface points.' if mine.get('solid_points_material_changed') else
        'Your module changed no sampled density or material; your masks probably select no points.')
       raise ValueError('Module had no visible effect: 0 exposed voxels added, removed or recoloured at radius 24 and 48. Sampled-point diagnostics for your module at radius 24: '+json.dumps(mine)+'. '+hint)
      effect=finer
     before_m,before_checks=self.check(before,24,record=False);after_m,after_checks=self.check(after,24,record=False)
     broken=[a for b,a in zip(before_checks,after_checks) if b['passed'] and not a['passed']]
     # Structural (base-stage) regressions are blocked; final-stage ones are coarse and near thresholds, so they warn.
     if any(r['stage']=='base' for r in broken):raise ValueError('Module broke previously passing base-stage requirement checks (radius 24): '+json.dumps([r for r in broken if r['stage']=='base'])+'. Landmasses before your module: '+json.dumps(before_m['landmasses']['largest'][:8])+'; after: '+json.dumps(after_m['landmasses']['largest'][:8])+'. Compare centroids/areas to see which regions your geometry joined or removed.')
     effect=dict(effect,requirement_warnings=broken) if broken else effect
     sb,sa=structure(before),structure(after);effect=dict(effect,structure=dict(before=sb,after=sa))
     if sa['detached_fraction']>sb['detached_fraction']+.02 or sa['pieces']>sb['pieces']:effect['structure_warning']='Your module created solid pieces detached from the main body ('+str(sa['pieces'])+' pieces, '+str(round(100*sa['detached_fraction'],1))+'% of exposed voxels detached). Intended only if you want floating geometry.'
     self.module_effects[job['id']]=effect;self.event(type='module_measured',worker=worker,job=job['id'],result=effect)
     with self.commit_lock:
      # Revalidate against the state committed now: teammates may have committed since this attempt started.
      current={**self.sources,**self.modules};now_before=self.render_sources(current,24,100000);now_after=self.render_sources({**current,job['id']+'.py':previous},24,100000)
      nb=self.check(now_before,24,record=False)[1];na=self.check(now_after,24,record=False)[1]
      clash=[a for b,a in zip(nb,na) if b['passed'] and not a['passed'] and a['stage']=='base']
      if clash:raise ValueError('Combined with modules teammates committed meanwhile, your module breaks passing base-stage requirement checks: '+json.dumps(clash)+'. Coordinate through read_peer_module.')
      with self.lock:
       self.modules[job['id']+'.py']=previous;self.quarantined.pop(job['id'],None);region=self.world['regions'][job['region']];region.update(detail_done=True,note=data['description'],features=[dict(name=job['name'],kind='generated',biome='custom material',center=job['center'],width=.1,height=.01)])
       self.save_sources();self.progress()
       revisions=self.out/'revisions';revisions.mkdir(exist_ok=True);(revisions/f"{job['id']}-{len(self.records):04d}.py").write_text(previous)
     self.event(type='detail_commit',job=job['id'],worker=worker,review=review,features=1);break
    except Exception as e:
     feedback=f'{type(e).__name__}: {e}';
     if 'remember' in locals():remember({'status':'error','error':feedback})
     self.event(type='invalid_detail',job=job['id'],worker=worker,error=feedback)
   else:self.event(type='unfinished_detail',job=job['id'],review=review or polish,polish=polish)
   if tracker:tracker.finish(job,polish)
 def phase(self,jobs,review=False,images=None,notes='',polish=None):
  tasks=queue.Queue()
  for job in jobs:tasks.put(job)
  tracker=PolishTracker(jobs,self.modules,self.lock) if (self.args.polish if polish is None else polish) else None
  with concurrent.futures.ThreadPoolExecutor(max_workers=self.args.workers) as pool:
   futures=[pool.submit(self.worker,w,tasks,review,images,notes,tracker) for w in range(self.args.workers)]
   for future in futures:future.result()
 def repair_shared(self,assessment,images):
  feedback='';history=[]
  for attempt in range(self.args.turns):
   context=dict(user_prompt=self.args.design,optional_constraints=self.constraints,assessment=assessment,requirement_status=self.requirement_status,measurements=measurement_summary(self.last_measurement) if self.last_measurement else None,sources={**self.sources,**self.modules},materials=self.materials,extent=self.args.extent,voxel_resolution_radius=self.args.radius,feedback=feedback)
   content=[{'type':'text','text':json.dumps(context)+'\nYou are the shared-code coordinator. Repair global causes of the visual problems in base.py and shared.py. Existing worker modules run afterwards in stable ID order; preserve their interfaces. Do not erase their work. Return both complete shared sources using write_shared_generator. If the shared code is already correct, return it unchanged and explain why. If previous_repair_attempts is present, study what each change did to the measurements and avoid oscillating between the same failures; reason geometrically about positions and sizes. Workers can subsequently revise their own modules.'}]
   content += [{'type':'image_url','image_url':{'url':img}} for img in images]
   message=None
   try:
    message=self.request([{'role':'system','content':API},{'role':'user','content':content}]+history,self.args.tokens,{'phase':'shared-code-review','worker':'coordinator','attempt':attempt},[SHARED_TOOL])
    data=call_arguments(message,'write_shared_generator');candidate={**self.sources,'base.py':data['base_source'],'shared.py':data['shared_source'],**({'map.py':data['map_source']} if isinstance(data.get('map_source'),str) and data['map_source'].strip() else {})}
    after=self.render_sources({**candidate,**self.modules},24,100000)
    if self.requirements:
     base_pass=lambda v:sum(r['passed'] for r in self.check(v,24,record=False)[1] if r['stage']=='base')
     was,now=base_pass(self.render_sources({**self.sources,**self.modules},24,100000)),base_pass(after)
     if now<was:raise ValueError(f'Your shared change reduces passing base-stage requirement checks from {was} to {now} (radius 24). Keep what already passes while fixing the rest.')
    revisions=self.out/'revisions';revisions.mkdir(exist_ok=True)
    atomic_json(revisions/f'shared-{len(self.records):04d}.json',dict(before=self.sources,after=candidate,description=data['description']))
    self.sources=candidate;self.last_shared_description=data['description'];self.save_sources();self.event(type='shared_code_commit',worker='coordinator',description=data['description']);return True
   except (ValueError,TypeError,KeyError,SyntaxError) as e:
    feedback=str(e);self.event(type='shared_code_rejected',error=feedback)
    if message and message.get('tool_calls'):history=tool_result(message,dict(status='error',error=feedback))
  self.event(type='unfinished_shared_review');return False
 def effect_brief(self,job_id):
  e=self.module_effects.get(job_id)
  if not e:return None
  return {k:e.get(k) for k in ('added','removed','recolored','sampled_point_changes','structure_warning','requirement_warnings') if e.get(k) is not None}
 def record_round(self,iteration,results,assessment):
  row=dict(iteration=iteration,elapsed=time.monotonic()-self.started,completion_tokens=sum(r.get('response',{}).get('usage',{}).get('completion_tokens',0) for r in self.records),requirements_passed=sum(r['passed'] for r in results),requirements_total=len(results),scores={k:v.get('score') for k,v in assessment.get('criteria',{}).items() if isinstance(v,dict)},repair_jobs=assessment.get('repair_jobs',[]),repair_shared=bool(assessment.get('repair_shared')))
  self.rounds.append(row);self.event(type='review_round',**row)
  with (self.out/'rounds.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 def metrics(self):
  usage=[r.get('response',{}).get('usage',{}) for r in self.records];elapsed=time.monotonic()-self.started;tokens=sum(u.get('completion_tokens',0) for u in usage)
  return dict(seconds=elapsed,workers=self.args.workers,requests=len(self.records),completion_tokens=tokens,prompt_tokens=sum(u.get('prompt_tokens',0) for u in usage),output_tokens_per_second=tokens/max(elapsed,.001),built_regions=len(self.modules),total_regions=len(self.jobs),source='local-model',neighbor_references=0,browser_inspections=sum(e['type']=='browser_inspection' for e in self.events),invalid_edits=sum(e['type']=='invalid_detail' for e in self.events),generator_execution_wall_seconds_sum=self.compile_seconds)
 def assemble(self,radius,max_voxels=2000000,final=False):
  """Render the committed workspace; quarantine a worker module that crashes at this resolution."""
  while True:
   try:return self.render_sources({**self.sources,**self.modules},radius,max_voxels,parallel=self.args.compile_workers,timeout=self.args.compile_timeout if final else None)
   except ValueError as e:
    names=[n for n in re.findall(r'File "(module-\d{3}\.py)"',str(e)) if n in self.modules]
    if not names:raise
    name=names[-1]
    with self.lock:self.quarantined[name[:-3]]=dict(source=self.modules.pop(name),error=str(e)[-3000:],radius=radius)
    self.event(type='module_quarantined',job=name[:-3],radius=radius,error=str(e)[-400:]);self.save_sources()
 def preview(self,label,radius=48):
  self.world['metrics']=self.metrics();voxels=self.assemble(radius,200000);self.last_voxels=voxels
  scene=artifact(self.world,voxels,self.materials,radius,self.constraints);path=self.out/(label+'.json');atomic_json(path,scene);return path
 def inspect(self,path,jobs,label):
  # Independent browser processes capture views concurrently; results are keyed by job as before.
  def capture(group):
   out={};browser=Browser(self.args.browser_url)
   try:
    for job in group:
     img=browser.inspect(path,job['center'],self.out/f"{label}-{job['id']}.png",overview=True);out[job['id']]=[img];self.event(type='browser_inspection',job=job['id'],worker='coordinator')
   finally:browser.close()
   return out
  n=max(1,min(4,len(jobs)));groups=[jobs[i::n] for i in range(n)];images={}
  with concurrent.futures.ThreadPoolExecutor(n) as pool:
   for part in pool.map(capture,groups):images.update(part)
  return {j['id']:images[j['id']] for j in jobs}
 def evaluate(self,path,images,results=None):
  data=json.loads(path.read_text());content=[{'type':'text','text':json.dumps(dict(user_prompt=self.args.design,explicit_constraints=self.constraints,measurements=measurement_summary(self.last_measurement) if self.last_measurement else data['metrics']['geography'],requirement_checks=results or [],review_history=self.rounds,assignments=[dict(id=j['id'],name=j['name'],instructions=j['instructions'][:300],committed=j['id']+'.py' in self.modules,quarantined=j['id'] in self.quarantined,last_measured_effect=self.effect_brief(j['id'])) for j in self.jobs]))+'''\nEvaluate this benchmark output from the screenshots against the ORIGINAL user prompt, not just the generated plan. Return JSON with criteria object: prompt_fidelity, geographic_coherence, detail_across_scales, visual_variety, visible_artifacts. Each contains score (1..5, higher is better) and evidence (specific observations). Also include limitations, repair_jobs (module IDs), repair_shared (boolean: whether global base/helper logic needs repair), repair_instruction, and summary. This is a model self-evaluation, not a ground-truth score. Be candid about missing requested elements and repetitive or simplistic geometry. Numeric voxel count/code length are NOT quality scores. Do not apply any unrequested continent, ocean or climate rules. Only cite detail actually visible at the supplied views. Use each assignment's last_measured_effect (exposed voxels it added/removed/recoloured, its solid/empty flips, structure warnings) to attribute problems to the modules that actually caused them; name only responsible modules in repair_jobs rather than all of them. review_history lists earlier rounds of this run (requirement results and your earlier scores). If the current state is clearly worse than an earlier round, you may set revert_to_round to that round's iteration number to restore the workspace as it was then; otherwise omit it. Reverting to a state identical to the current one does nothing; request repairs instead. Every FAILED requirement check must be addressed: name the module(s) responsible in repair_jobs, or set repair_shared if the cause is in base/shared code, and say how to fix it in repair_instruction.'''}]
  for img in images:content.append({'type':'image_url','image_url':{'url':img}})
  try:
   result=parse_json(self.request([{'role':'user','content':content}],8000,{'phase':'quality-review'}))
   if not isinstance(result.get('criteria'),dict):raise ValueError('Malformed quality assessment')
   return result
  except Exception as e:
   self.event(type='quality_unavailable',error=str(e))
   return dict(criteria={},status='unavailable',limitations=[str(e)],repair_jobs=[],summary='Quality assessment unavailable; geometry validity is reported independently.')
 def run(self):
  self.world['status']='planning';self.progress();self.prepare_foundation();self.plan()
  if self.stop_requested():raise RuntimeError('Stopped by user before the base was ready')
  self.base_checkpoint()
  if self.stop_requested():raise RuntimeError('Stopped by user before workers started')
  self.world['status']='build';self.phase(self.jobs)
  incomplete=[j for j in self.jobs if j['id']+'.py' not in self.modules]
  if incomplete and not self.winding_down():self.phase(incomplete)
  if not self.modules:raise RuntimeError('No worker module committed; sources and metrics retained')
  missing=[j['id'] for j in self.jobs if j['id']+'.py' not in self.modules]
  if missing:self.event(type='modules_missing_after_build',jobs=missing)  # review rounds retry them
  self.world['status']='review';self.progress();preview=self.preview('assembled-preview');images=self.inspect(preview,self.jobs,'review')
  if not self.winding_down():self.phase(self.jobs,True,images,polish=self.args.review_scope=='all' and self.args.polish)
  scene=preview;selected=self.jobs[::max(1,len(self.jobs)//4)][:4]  # used by the final step even if no review round runs
  assessment=None;hold=16000 if self.budget.reserve(16000) else 0
  for iteration in range(0 if self.stop_requested() else self.args.review_rounds+1):
   scene=self.preview(f'evaluation-{iteration}',64);m,results=self.check(self.last_voxels,64);failed=[r for r in results if not r['passed']]
   selected=self.jobs[::max(1,len(self.jobs)//4)][:4];views=self.inspect(scene,selected,f'evaluation-{iteration}')
   browser=Browser(self.args.browser_url)
   try:
    close=browser.inspect(scene,selected[0]['center'],self.out/f'evaluation-{iteration}-close.png',detail=True)
   finally:browser.close()
   images=[v[0] for v in views.values()]+[close]
   assessment=self.evaluate(scene,images,results);atomic_json(self.out/f'quality-{iteration}.json',assessment);self.record_round(iteration,results,assessment)
   self.round_snapshots.append(dict(sources=dict(self.sources),modules=dict(self.modules)))
   target=assessment.get('revert_to_round')
   if type(target) is int and 0<=target<iteration and self.round_snapshots[target]!=self.round_snapshots[-1]:
    # The model chose to restore an earlier state; the next round re-evaluates it.
    snap=self.round_snapshots[target]
    with self.lock:self.sources=dict(snap['sources']);self.modules=dict(snap['modules']);self.quarantined={}
    self.save_sources();self.event(type='workspace_reverted',iteration=iteration,to_round=target)
    if iteration==self.args.review_rounds:break
    continue
   repairs={j['id'] for j in self.jobs if j['id'] in assessment.get('repair_jobs',[])}
   if not failed and not repairs and not assessment.get('repair_shared'):self.event(type='review_converged',iteration=iteration);break
   if iteration==self.args.review_rounds:break
   if self.winding_down() or self.budget.remaining<self.args.tokens*2:self.event(type='review_budget_reserve',iteration=iteration,remaining_tokens=self.budget.remaining);break
   self.world['status']=f'repair round {iteration+1}';self.progress()
   if assessment.get('repair_shared') or (failed and not repairs):self.repair_shared(dict(assessment,failed_requirements=failed),images)
   instruction=assessment.get('repair_instruction','');polish='Polish round: the reviewer did not name your module. Improve visible detail and relief within your assignment, without breaking requirement checks. Reviewer summary: '+str(assessment.get('summary',''))[:1500]
   if self.args.review_scope=='all':self.phase(self.jobs,True,views,{j['id']:(instruction if j['id'] in repairs else polish) for j in self.jobs})
   else:
    # Only the modules the reviewer named are rewritten; missing or quarantined ones are always retried.
    targets=[j for j in self.jobs if j['id'] in repairs or j['id']+'.py' not in self.modules]
    if targets:self.phase(targets,True,views,instruction,polish=False)
  self.budget.refund(hold)
  self.world['status']='compiling';self.progress();voxels=self.assemble(self.args.radius,final=True)
  self.world['metrics']=self.metrics();final=artifact(self.world,voxels,self.materials,self.args.radius,self.constraints)
  final_measure,final_checks=self.check(voxels,self.args.radius)
  preview_data=json.loads(scene.read_text());final['lod']=dict(radius=preview_data['radius'],voxels=preview_data['voxels'])
  final['status']='review';atomic_json(self.out/'final-candidate.json',final)
  final_views=self.inspect(self.out/'final-candidate.json',selected,'final-overview');browser=Browser(self.args.browser_url)
  try:
   close=browser.inspect(self.out/'final-candidate.json',selected[0]['center'],self.out/'final-close.png',detail=True)
  finally:browser.close()
  assessment=self.evaluate(self.out/'final-candidate.json',[v[0] for v in final_views.values()]+[close],final_checks);atomic_json(self.out/'quality-final.json',assessment)
  final['metrics'].update(self.metrics());final['status']='complete';final['global_review']=dict(evaluation_complete=True,quality=assessment,scope='Local model self-assessment of the final WebGL overview and close-up views; not an independent benchmark score')
  final['quality']=assessment;final['benchmark']=dict(track='tool-assisted' if self.library else 'fresh',constraints=self.constraints,original_prompt=self.args.design,foundation=self.foundation_info,module_effects=self.module_effects,source_hashes={k:hashlib.sha256(v.encode()).hexdigest() for k,v in {**self.sources,**self.modules}.items()},validity='Sandboxed generator execution and finite bounded geometry',stopped_early=self.stop_requested(),quality_is_self_assessment=True,harness=self.harness,requirements=self.requirements,requirement_results=final_checks,requirements_passed=all(r['passed'] for r in final_checks),rounds=self.rounds,measurements=measurement_summary(final_measure))
  atomic_json(self.out/'planet.json',final);self.world.update(status='complete',metrics=final['metrics'],global_review=final['global_review']);self.progress()
  atomic_json(self.out/'module-effects.json',self.module_effects);atomic_json(self.out/'metrics.json',final['metrics']);atomic_json(self.out/'toolkit.json',dict(schema='planetbench-toolkit-1',foundation=self.foundation_info,origin=str(self.out),seed=self.args.seed,model=self.args.model,materials=self.materials,creation_metrics=final['metrics'],parents=[self.library_origin] if self.library_origin else [],sources=[dict(name=k,source=v,sha256=hashlib.sha256(v.encode()).hexdigest()) for k,v in {**self.sources,**self.modules}.items()]))
  if self.args.publish:atomic_json(self.args.publish,final)


def main():
 p=parser();p.set_defaults(tokens=32768,turns=4,request_timeout=600,budget=300000,subdivisions=3,radius=167,workers=8,seconds=1800)
 p.add_argument('--foundation',choices=['provided','agent','inherited'],default='provided')
 p.add_argument('--thinking',action=__import__('argparse').BooleanOptionalAction,default=True)
 p.add_argument('--design',default='Invent a coherent, visually interesting voxel planet. Choose its geography and materials; reveal meaningful detail when zoomed in.')
 p.add_argument('--constraints',default='{}');p.add_argument('--max-tasks',type=int,default=24);p.add_argument('--plan-tokens',type=int,default=45056);p.add_argument('--extent',type=float,default=1.3);p.add_argument('--generator-timeout',type=int,default=270);p.add_argument('--review-rounds',type=int,default=8);p.add_argument('--reserve-seconds',type=int,default=420);p.add_argument('--base-attempts',type=int,default=8);p.add_argument('--compile-workers',type=int,default=12);p.add_argument('--polish',action=__import__('argparse').BooleanOptionalAction,default=True);p.add_argument('--review-scope',choices=['named','all'],default='named');p.add_argument('--map-attempts',type=int,default=10);p.add_argument('--planner-thinking',action=__import__('argparse').BooleanOptionalAction,default=True);p.add_argument('--compile-timeout',type=int,default=600);p.add_argument('--library');p.add_argument('--library-reads',type=int,default=16);args=p.parse_args();args.resume=None
 if not 0<=args.library_reads<=256 or not 1<=args.max_tasks<=64 or not 1<=args.extent<=2 or not 32<=args.radius<=256:raise SystemExit('Invalid execution limits')
 team=Workshop(args);monitor=RunMonitor(team);error=None
 try:team.run()
 except BaseException as e:error=f'{type(e).__name__}: {e}';raise
 finally:
  report=monitor.finish(error)
  if error is None:
   result=json.loads((team.out/'planet.json').read_text());result['metrics']['performance']=report;atomic_json(team.out/'planet.json',result);atomic_json(team.out/'metrics.json',result['metrics'])
   if args.publish:
    destination=Path(args.publish);atomic_json(destination,result);atomic_json(destination.parent/'performance.json',report);atomic_json(destination.parent/'quality.json',result['quality']);atomic_json(destination.parent/'toolkit.json',json.loads((team.out/'toolkit.json').read_text()))
  print(json.dumps(dict(status=report['status'],wall_seconds=report['wall_seconds'],requests=report['requests']),indent=2),flush=True)

if __name__=='__main__':main()
