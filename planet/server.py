#!/usr/bin/env python3
"""PlanetBench viewer, single-build launcher and independent live monitor."""
import argparse,copy,json,math,os,secrets,shutil,signal,subprocess,sys,threading,time,urllib.parse
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from live import LiveRun
from world import atomic_json
ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'planet/web'
RUNS=ROOT/'results/planet/dashboard'
ACTIVE={'starting','planning','build','review','running','compiling'}
# Builds and gallery thumbnails need the same Node for the WebGL capture tool.
os.environ.setdefault('PLANET_NODE','/home/jc230/.nvm/versions/node/v24.12.0/bin/node')


def validate_settings(data):
 if not isinstance(data,dict):raise ValueError('Expected an object')
 if set(data)-{'target_voxels','instructions','workers','seed','mode','foundation','constraints','token_budget','time_limit','max_tasks','extent','library_run','thinking','plan_tokens','code_tokens'}:raise ValueError('Unknown build setting')
 target=data.get('target_voxels',480000);workers=data.get('workers',8);seed=data.get('seed')
 if type(target) is not int or not 200000<=target<=750000:raise ValueError('Target surface voxels must be 200,000–750,000')
 if type(workers) is not int or not 1<=workers<=8:raise ValueError('Workers must be 1–8')
 if seed is None:seed=secrets.randbelow(2**31)
 if type(seed) is not int or not 0<=seed<2**31:raise ValueError('Seed must be an integer from 0 to 2,147,483,647')
 prompt=data.get('instructions','')
 if not isinstance(prompt,str) or len(prompt)>12000:raise ValueError('Additional instructions must be text, up to 12,000 characters')
 radius=max(128,min(256,round(205*math.sqrt(target/482000))))
 mode=data.get('mode','recipes')
 thinking=data.get('thinking',mode=='workspace')
 if type(thinking) is not bool:raise ValueError('thinking must be boolean')
 if mode not in ['workspace','recipes']:raise ValueError('Unknown benchmark mode')
 foundation=data.get('foundation','provided')
 if foundation not in ['provided','agent','inherited']:raise ValueError('Unknown foundation mode')
 constraints=data.get('constraints',{})
 if not isinstance(constraints,dict) or set(constraints)-{'continents','ocean_percent','ocean_tolerance'}:raise ValueError('Unknown constraint')
 for key,lo,hi in [('continents',1,12),('ocean_percent',0,100),('ocean_tolerance',0,25)]:
  if key in constraints and (type(constraints[key]) is not int or not lo<=constraints[key]<=hi):raise ValueError('Invalid '+key)
 limits={}
 for key,default,lo,hi in [('token_budget',300000 if mode=='workspace' else 1500000,10000,2000000),('time_limit',1800 if mode=='workspace' else 3600,60,7200),('max_tasks',24,1,54),('plan_tokens',45056,1024,45056),('code_tokens',32768,1024,40000)]:
  value=data.get(key,default)
  if type(value) is not int or not lo<=value<=hi:raise ValueError('Invalid '+key)
  limits[key]=value
 extent=data.get('extent',1.3)
 if type(extent) not in (float,int) or not 1<=extent<=2:raise ValueError('Execution extent must be 1..2')
 library=data.get('library_run','')
 if not isinstance(library,str) or library and (not library.startswith('planet-') or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in library) or not (WEB/'worlds'/library/'toolkit.json').is_file()):raise ValueError('Unknown reusable toolkit')
 if mode=='workspace' and foundation=='inherited':
  if not library:raise ValueError('Choose a toolkit for an inherited foundation')
  kit=json.loads((WEB/'worlds'/library/'toolkit.json').read_text())
  if not any(e.get('name')=='foundation.py' for e in kit.get('sources',[])):raise ValueError('This toolkit predates the foundation interface; choose a newer toolkit')
 return dict(target_voxels=target,radius=radius,workers=workers,seed=seed,instructions=prompt.strip(),mode=mode,foundation=foundation,thinking=thinking,constraints=constraints,extent=extent,library_run=library,**limits)


class Manager:
 def __init__(self):
  RUNS.mkdir(parents=True,exist_ok=True);self.lock=threading.RLock();self.current=None;self.process=None;self.live=None;self.snapshot=None;self.history=[];self.archived={};self.stop=threading.Event()
  self.state_path=RUNS/'index.json';self.queue_path=RUNS/'queue.json'
  self.queue=json.loads(self.queue_path.read_text()) if self.queue_path.exists() else []
  if self.state_path.exists():self.history=json.loads(self.state_path.read_text())
  for r in self.history:
   if r['status'] in ACTIVE:r.update(status='interrupted',error='Server restarted before this build completed',finished=time.time())
  if self.history:
   self.current=self.history[-1];self.live=LiveRun(RUNS/self.current['id'],self.current['settings']['workers']);self.update_snapshot()
  self.save();threading.Thread(target=self.observe,daemon=True).start()
 def save(self):atomic_json(self.state_path,self.history);atomic_json(self.queue_path,self.queue)
 def catalog(self,run,artifact=None):
  path=WEB/'worlds/index.json';cat=json.loads(path.read_text());entries=cat['worlds'];entry=next((w for w in entries if w['id']==run['id']),None)
  if not entry:entry=dict(id=run['id'],queued_extra=False,artifact=f"worlds/{run['id']}/planet.json");entries.append(entry)
  entry.update(title=run.get('title','PlanetBench build'),status='ready' if run['status']=='complete' else 'building' if run['status'] in ACTIVE else 'needs-repair',started=run['started'])
  if artifact:entry.update(benchmark_mode=artifact.get('benchmark_mode','recipes'),title=artifact['title'],voxels=artifact['metrics']['voxels'],features=artifact['metrics']['features'],ocean_fraction=artifact['metrics']['geography']['ocean_fraction'],major_landmasses=artifact['metrics']['geography']['major_landmasses'],finished=time.time())
  atomic_json(path,cat)
 def busy(self):return self.process is not None and self.process.poll() is None
 def submit(self,settings):
  """Start now if the GPU is free, otherwise queue the build."""
  with self.lock:
   if not self.busy() and not self.queue:return dict(started=True,run=self.start(settings))
   job=dict(id='job-'+secrets.token_hex(4),settings=settings,queued=time.time());self.queue.append(job);self.save()
   return dict(started=False,job=copy.deepcopy(job),position=len(self.queue))
 def remove_queued(self,job_id):
  with self.lock:
   before=len(self.queue);self.queue=[j for j in self.queue if j['id']!=job_id]
   if len(self.queue)==before:raise KeyError(job_id)
   self.save()
 def request_stop(self,run_id):
  """Graceful for the workspace track (workers finish current requests, what exists is published); immediate for recipes."""
  with self.lock:
   r=self.current
   if not r or r['id']!=run_id or not self.busy():raise KeyError(run_id)
   r['stop_requested']=time.time()
   if r['settings']['mode']=='workspace':(RUNS/run_id).mkdir(parents=True,exist_ok=True);(RUNS/run_id/'STOP').write_text('requested from dashboard\n')
   else:os.killpg(self.process.pid,signal.SIGINT)
   self.save()
 def start(self,settings):
  with self.lock:
   if self.busy():raise RuntimeError('A planet is already building.')
   ident='planet-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3);out=RUNS/ident;pub=WEB/'worlds'/ident/'planet.json'
   cmd=[sys.executable,str(ROOT/'planet/planetbench.py'),'--mode',settings['mode'],'--output',str(out),'--publish',str(pub),'--workers',str(settings['workers']),'--radius',str(settings['radius']),'--budget',str(settings['token_budget']),'--seconds',str(settings['time_limit']),'--seed',str(settings['seed'])]
   if settings['mode']=='workspace':
    cmd+=['--foundation',settings['foundation'],'--plan-tokens',str(settings['plan_tokens']),'--tokens',str(settings['code_tokens']),'--thinking' if settings['thinking'] else '--no-thinking','--constraints',json.dumps(settings['constraints']),'--max-tasks',str(settings['max_tasks']),'--extent',str(settings['extent'])]
    if settings['library_run']:cmd+=['--library',str(WEB/'worlds'/settings['library_run']/'toolkit.json')]
   else:cmd+=['--subdivisions','8','--jobs','192','--atlas-rows','512','--tokens','2200','--plan-tokens','4096','--turns','6']
   if settings['instructions']:cmd+=['--design',settings['instructions']]
   env=dict(os.environ,OPENBLAS_NUM_THREADS='1')
   run=dict(id=ident,status='starting',started=time.time(),settings=settings,title='Planning a new world',url=f'/?world={ident}',report_url=f'/worlds/{ident}/performance.json')
   with (RUNS/(ident+'.log')).open('wb') as log:self.process=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   self.current=run;self.history.append(run);self.live=LiveRun(out,settings['workers']);self.snapshot=None;self.save();self.catalog(run);return copy.deepcopy(run)
 def update_snapshot(self):
  if not self.current:return
  r=self.current;elapsed=max(0,r.get('finished',time.time())-r['started']);terminal=r['status'] not in ACTIVE
  live=self.live.refresh(elapsed,terminal)
  if self.process is not None and self.process.poll() is None:
   r['status']=live['phase'] if live['phase'] in ACTIVE else 'running'
  r['title']=live['title'];self.snapshot={**copy.deepcopy(r),**live,'status':r['status']}
  m=WEB/'worlds'/r['id']/'map.png'
  if m.exists():self.snapshot['map_url']=f"/worlds/{r['id']}/map.png?v={m.stat().st_mtime_ns}"
  # Final accounting is stored once, while running updates remain in memory.
  if terminal:self.snapshot['report_url']=r['report_url'] if (WEB/'worlds'/r['id']/'performance.json').exists() else None
 def complete(self):
  r=self.current;out=RUNS/r['id'];artifact=out/'planet.json';accepted=None
  if self.process.returncode==0 and artifact.exists():
   data=json.loads(artifact.read_text())
   if data.get('status')=='complete' and (data.get('version',0)>=4 or data.get('global_review',{}).get('approved')) and data['metrics']['geography']['passed']:accepted=data
  r['finished']=time.time();r['status']='complete' if accepted else 'stopped' if r.get('stop_requested') else 'failed'
  if accepted:
   r['title']=accepted['title'];r['actual_voxels']=accepted['metrics']['voxels']
  else:
   perf=out/'performance.json'
   r['error']=json.loads(perf.read_text()).get('error') if perf.exists() else 'Build exited before a performance report was written'
   r['error']=r['error'] or 'Build did not pass publication checks'
   if perf.exists():atomic_json(WEB/'worlds'/r['id']/'performance.json',json.loads(perf.read_text()))
  self.catalog(r,accepted);self.save();self.process=None
  threading.Thread(target=self.publish_meta,args=(r['id'],),daemon=True).start()
 def publish_meta(self,run_id):
  try:
   import gallery;gallery.write_meta(run_id)
  except Exception as e:print(f'Gallery metadata for {run_id}: {type(e).__name__}: {e}',file=sys.stderr,flush=True)
 def observe(self):
  while not self.stop.wait(1):
   try:
    with self.lock:
     if self.process is not None and self.process.poll() is not None:self.complete()
     if not self.busy() and self.queue:self.start(self.queue.pop(0)['settings']);self.save()
     self.update_snapshot()
   except Exception as e:print(f'Observer: {type(e).__name__}: {e}',file=sys.stderr,flush=True)
 def status(self,ident=None):
  with self.lock:
   if ident is None or self.current and ident==self.current['id']:return dict(copy.deepcopy(self.snapshot or dict(status='idle',agents=[],tiles=[])),queue=copy.deepcopy(self.queue))
   run=next((r for r in self.history if r['id']==ident),None)
   if not run:raise KeyError(ident)
   if ident not in self.archived:self.archived[ident]=dict(run,**LiveRun(RUNS/ident,run['settings']['workers']).refresh(run.get('finished',time.time())-run['started'],True))
   return copy.deepcopy(self.archived[ident])


ANALYSIS_LOCK=threading.Lock()


def planet_file(world_id):
 if world_id=='baseline':return WEB/'baseline.json'
 if not all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in world_id) or not world_id:raise KeyError(world_id)
 path=WEB/'worlds'/world_id/'planet.json'
 if not path.exists():raise KeyError(world_id)
 return path


def analysis_for(ids,grid=None):
 """Complexity measures on one shared comparison grid, cached per planet and grid."""
 import analysis
 paths=[planet_file(i) for i in ids];loaded={}
 def cache(path,g):return path.parent/(f'analysis-{path.stem}-g{g}.json' if path.name!='planet.json' else f'analysis-g{g}.json')
 def load(i,path):
  if i not in loaded:loaded[i]=analysis.load_planet(path)
  return loaded[i]
 if grid is None:
  radii=[]
  for i,path in zip(ids,paths):
   hit=next((cache(path,g) for g in analysis.GRIDS if cache(path,g).exists()),None)
   radii.append(json.loads(hit.read_text())['metrics']['radius'] if hit else load(i,path)['radius'])
  grid=analysis.best_grid(radii)
 results=[]
 with ANALYSIS_LOCK:
  for i,path in zip(ids,paths):
   c=cache(path,grid);stamp=path.stat().st_mtime
   if c.exists():
    r=json.loads(c.read_text())
    if r.get('version')==analysis.ANALYSIS_VERSION and r.get('planet_mtime')==stamp:results.append(dict(r,id=i));continue
   r=analysis.analyse(load(i,path),grid);r['planet_mtime']=stamp;atomic_json(c,r);results.append(dict(r,id=i))
 return dict(grid=grid,metrics=analysis.METRICS,planets=results)


def gallery_listing():
 """Small per-world metadata for the gallery page; builds without metadata yet are listed from the catalog."""
 worlds=[]
 cat=json.loads((WEB/'worlds/index.json').read_text())['worlds'] if (WEB/'worlds/index.json').exists() else []
 seen=set()
 for folder in (WEB/'worlds').iterdir():
  meta=folder/'meta.json'
  if folder.is_dir() and meta.exists():
   try:worlds.append(json.loads(meta.read_text()));seen.add(folder.name)
   except ValueError:pass
 for entry in cat:
  if entry['id'] not in seen:worlds.append(dict(id=entry['id'],title=entry.get('title'),status=entry.get('status'),started=entry.get('started'),url=f"./?world={entry['id']}"))
 worlds.sort(key=lambda w:-(w.get('finished') or w.get('started') or 0))
 return dict(worlds=worlds)


class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(WEB),**kwargs)
 def json(self,status,data):
  body=json.dumps(data,separators=(',',':')).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path).path
  if path=='/api/status':
   ident=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('id',[None])[0]
   try:self.json(200,self.server.manager.status(ident))
   except KeyError:self.json(404,dict(error='Unknown run'))
  elif path=='/api/builds':
   with self.server.manager.lock:self.json(200,self.server.manager.history)
  elif path=='/api/gallery':self.json(200,gallery_listing())
  elif path=='/api/analysis':
   q=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query);ids=[i for i in q.get('ids',[''])[0].split(',') if i][:6]
   grid=q.get('grid',[None])[0]
   try:self.json(200,analysis_for(ids,int(grid) if grid else None))
   except KeyError as e:self.json(404,dict(error=f'Unknown planet {e}'))
   except ValueError as e:self.json(400,dict(error=str(e)))
  elif path=='/api/queue':
   with self.server.manager.lock:self.json(200,copy.deepcopy(self.server.manager.queue))
  else:super().do_GET()
 def do_POST(self):
  origin=self.headers.get('Origin');host=self.headers.get('Host')
  if not origin or urllib.parse.urlsplit(origin).netloc!=host or self.headers.get('Sec-Fetch-Site')=='cross-site':self.json(403,dict(error='Use the build form on this server'));return
  parts=self.path.strip('/').split('/')
  if len(parts)==4 and parts[:2]==['api','builds'] and parts[3]=='stop':
   try:self.server.manager.request_stop(parts[2]);self.json(202,dict(stopping=parts[2]))
   except KeyError:self.json(404,dict(error='That build is not running'))
   return
  if len(parts)==4 and parts[:2]==['api','queue'] and parts[3]=='remove':
   try:self.server.manager.remove_queued(parts[2]);self.json(200,dict(removed=parts[2]))
   except KeyError:self.json(404,dict(error='That job is no longer queued'))
   return
  if self.path!='/api/builds':self.json(404,dict(error='Unknown endpoint'));return
  if self.headers.get('Content-Type','').split(';')[0]!='application/json':self.json(415,dict(error='JSON required'));return
  try:
   size=int(self.headers.get('Content-Length','0'))
   if not 0<size<=65536:raise ValueError('Invalid request size')
   settings=validate_settings(json.loads(self.rfile.read(size)))
   self.json(202,self.server.manager.submit(settings))
  except (ValueError,TypeError,json.JSONDecodeError) as e:self.json(400,dict(error=str(e)))
  except RuntimeError as e:self.json(409,dict(error=str(e)))
  except OSError:self.json(503,dict(error='Could not start the build process'))
 def log_message(self,format,*args):
  if args and str(args[0]).startswith('POST'):super().log_message(format,*args)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--host',default='0.0.0.0');p.add_argument('--port',type=int,default=8095);args=p.parse_args()
 server=ThreadingHTTPServer((args.host,args.port),Handler);server.manager=Manager()
 print(f'PlanetBench serving {args.host}:{args.port}',flush=True);server.serve_forever()
