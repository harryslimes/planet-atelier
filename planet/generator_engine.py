"""Host-side validation and compilation of sandboxed model-authored generators."""
import hashlib,json,math,os,shutil,subprocess,sys,tempfile,time
from collections import deque
from pathlib import Path
import numpy as np
from world import atomic_json,locate
ROOT=Path(__file__).resolve().parents[1]

def validate_materials(materials):
 if not isinstance(materials,list) or not 1<=len(materials)<=128:raise ValueError('Provide 1..128 materials')
 names=set()
 for m in materials:
  if not isinstance(m.get('name'),str) or not m['name'] or m['name'] in names:raise ValueError('Material names must be nonempty and unique')
  names.add(m['name']);rgb=m.get('color')
  if not isinstance(rgb,list) or len(rgb)!=3 or any(type(x) is not int or not 0<=x<=255 for x in rgb):raise ValueError('Colors are [R,G,B] integers 0..255')
  if type(m.get('emission',0)) not in (int,float) or not 0<=m.get('emission',0)<=1:raise ValueError('emission must be 0..1')
  if type(m.get('ocean',False)) is not bool:raise ValueError('ocean must be true or false')
 return materials

def _sandbox(sources,config,timeout,outputs=None):
 """Run one sandboxed generator process; returns (voxels, stats, chunk meta or None)."""
 with tempfile.TemporaryDirectory(prefix='planet-generator-') as tmp:
  root=Path(tmp);work=root/'work';output=root/'output';work.mkdir();output.mkdir()
  for name,code in sources.items():(work/name).write_text(code)
  atomic_json(work/'config.json',config)
  cmd=['bwrap','--unshare-all','--die-with-parent','--new-session','--clearenv','--ro-bind','/usr','/usr','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--proc','/proc','--dev','/dev','--tmpfs','/tmp','--ro-bind',str(Path(sys.prefix)),str(Path(sys.prefix)),'--ro-bind',str(Path(sys.base_prefix)),str(Path(sys.base_prefix)),'--ro-bind',str(work),'/work','--bind',str(output),'/output','--ro-bind',str(ROOT/'planet/generator_runtime.py'),'/runner.py','--ro-bind',str(ROOT/'planet/foundation_contract.py'),'/foundation_contract.py','--chdir','/work','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PYTHONDONTWRITEBYTECODE','1','--setenv','PYTHONHASHSEED','0',sys.executable,'/runner.py']
  if 'foundation.py' not in sources:cmd[1:1]=['--ro-bind',str(ROOT/'planet/geometry_primitives.py'),'/geometry_primitives.py']
  with tempfile.TemporaryFile() as errors:
   result=subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=errors,timeout=timeout)
   if result.returncode:
    errors.seek(0,2);size=errors.tell();errors.seek(max(0,size-6000))
    text=errors.read().decode(errors='replace')
    if result.returncode in (-24,152) or 'CPU time limit' in text:text+='\nGenerator exceeded its CPU-time limit; simplify per-point work or use fewer noise octaves.'
    raise ValueError(text or 'Generator process failed')
  if outputs:
   arrays=[]
   for name in outputs:
    f=output/name
    if f.is_symlink() or not f.is_file():raise ValueError('Map output missing')
    arrays.append(np.array(np.load(f,allow_pickle=False)))
   return tuple(arrays)
  target=output/'voxels.npy'
  if target.is_symlink() or not target.is_file():raise ValueError('Generator output must be a regular array file')
  voxels=np.array(np.load(target,allow_pickle=False,mmap_mode='r'))
  def small_json(name):
   f=output/name
   return json.loads(f.read_text()) if f.is_file() and not f.is_symlink() and f.stat().st_size<1000000 else None
  return voxels,small_json('module-stats.json') or {},small_json('chunk.json')


def sample_map(sources,materials,context,rows=96,timeout=120):
 """Run map.py's terrain() on a rows x 2*rows lat/lon grid (row 0 = south, column 0 = longitude -180). Returns (elevation, material)."""
 validate_materials(materials)
 for name,code in sources.items():
  if name not in ['shared.py','foundation.py','map.py']:continue
  if not isinstance(code,str) or len(code)>100000:raise ValueError('Generator source too large')
  compile(code,name,'exec')
 config=dict(mode='map',map_rows=int(rows),radius=1,extent=1.3,context=context,materials=materials,modules=[],max_voxels=1,cpu_seconds=max(30,int(timeout)))
 return _sandbox({k:v for k,v in sources.items() if k in ('shared.py','foundation.py','map.py')},config,timeout,outputs=('map-elevation.npy','map-material.npy'))


def execute(sources,materials,radius,context,extent=1.3,max_voxels=2000000,timeout=270,stats=False,parallel=1):
 validate_materials(materials)
 for name,code in sources.items():
  if name not in ['base.py','shared.py','foundation.py','map.py'] and not (name.startswith('module-') and name.endswith('.py') and name[7:-3].isdigit()):raise ValueError('Invalid module filename')
  if not isinstance(code,str) or len(code)>100000:raise ValueError('Generator source too large')
  compile(code,name,'exec')
 config=dict(radius=radius,extent=extent,context=context,materials=materials,modules=sorted(n for n in sources if n.startswith('module-')),max_voxels=max_voxels,cpu_seconds=max(30,int(timeout)))
 bound=math.ceil(radius*extent)
 if parallel<=1:
  voxels,module_stats,_=_sandbox(sources,config,timeout)
 else:
  import concurrent.futures
  edges=np.linspace(-bound,bound+1,parallel+1).astype(int)
  ranges=[(int(a),int(b)-1) for a,b in zip(edges[:-1],edges[1:]) if b>a]
  with concurrent.futures.ThreadPoolExecutor(len(ranges)) as pool:
   parts=list(pool.map(lambda r:_sandbox(sources,dict(config,z_range=list(r)),timeout),ranges))
  voxels=np.concatenate([v for v,_,_ in parts]);module_stats={}
  for _,st,_ in parts:
   for name,row in st.items():
    agg=module_stats.setdefault(name,dict.fromkeys(row,0))
    for k,v in row.items():agg[k]+=v
  if not len(voxels):raise ValueError('Generator produced no surface')
  boundary=sum(m['boundary'] for _,_,m in parts if m)
  far={k:v.get('made_solid_beyond_r1_25',v.get('solid_beyond_r1_25',0)) for k,v in module_stats.items()};far={k:v for k,v in far.items() if v}
  if boundary:raise ValueError(str(boundary)+(' Sampled points made solid beyond radius 1.25, by source: '+json.dumps(far)+'. Bound your solids radially, e.g. only raise terrain where r is close to 1.' if far else '')+' occupied boundary voxels: the function must actually return empty density outside the intended object. Geometry reaches the execution envelope. Input coordinates are NORMALIZED: nominal planet radius is 1.0, not the voxel resolution. Zero/negative density is empty; positive is solid. Leave empty space at every execution-cube boundary.')
 if voxels.ndim!=2 or voxels.shape[1]!=4 or not 1<=len(voxels)<=max_voxels or not np.issubdtype(voxels.dtype,np.integer):raise ValueError('Invalid voxel output')
 if ((voxels[:,:3]<=-math.ceil(radius*extent))|(voxels[:,:3]>=math.ceil(radius*extent))).any() or (voxels[:,3]<0).any() or (voxels[:,3]>=len(materials)).any():raise ValueError('Invalid voxel coordinates/materials')
 if len(np.unique(voxels[:,:3],axis=0))!=len(voxels):raise ValueError('Duplicate coordinates')
 voxels=voxels.astype(np.int16)
 return (voxels,module_stats) if stats else voxels

def geography(voxels,materials,constraints):
 # Outermost visible material on a spherical projection; generic, including custom solids.
 p=voxels[:,:3].astype(float);r=np.linalg.norm(p,axis=1);keep=r>0;p=p[keep];r=r[keep];mat=voxels[keep,3]
 rows,cols=90,180;lon=np.arctan2(p[:,0],p[:,2]);lat=np.arcsin(p[:,1]/r)
 x=np.floor((lon+math.pi)/(2*math.pi)*cols).astype(int)%cols;y=np.minimum(rows-1,np.floor((lat+math.pi/2)/math.pi*rows).astype(int));idx=y*cols+x
 grid=np.full(rows*cols,-1,int);order=np.argsort(r);grid[idx[order]]=mat[order];grid=grid.reshape(rows,cols)
 for _ in range(6):
  for axis,shift in [(1,1),(1,-1),(0,1),(0,-1)]:
   neighbor=np.roll(grid,shift,axis);grid=np.where(grid<0,neighbor,grid)
 ocean_ids=[i for i,m in enumerate(materials) if m.get('ocean',False)];ocean=np.isin(grid,ocean_ids);land=(grid>=0)&~ocean
 weights=np.cos((np.arange(rows)+.5)*math.pi/rows-math.pi/2)[:,None]*np.ones((1,cols));seen=np.zeros_like(land);components=[]
 for a,b in zip(*np.where(land)):
  if seen[a,b]:continue
  queue=deque([(a,b)]);seen[a,b]=True;area=0
  while queue:
   i,j=queue.popleft();area+=weights[i,j]
   for ni,nj in [(i-1,j),(i+1,j),(i,(j-1)%cols),(i,(j+1)%cols)]:
    if 0<=ni<rows and land[ni,nj] and not seen[ni,nj]:seen[ni,nj]=True;queue.append((ni,nj))
  components.append(float(area/weights.sum()))
 major=sum(a>.005 for a in components);fraction=float(weights[ocean].sum()/weights.sum());checks={'valid_geometry':True}
 if constraints.get('continents') is not None:checks['requested_continents']=major==constraints['continents']
 if constraints.get('ocean_percent') is not None:checks['requested_ocean_coverage']=abs(fraction*100-constraints['ocean_percent'])<=constraints.get('ocean_tolerance',5)
 return dict(ocean_fraction=fraction,major_landmasses=major,nonpolar_snow_fraction=0,checks=checks,passed=True,constraints_passed=all(checks.values()),targets=constraints,
  measurement='Outermost material projected to 90x180 angular cells; major landmass threshold 0.5% of sphere. Snow not measured.',material_voxel_counts={m['name']:int((voxels[:,3]==i).sum()) for i,m in enumerate(materials)})

def artifact(world,voxels,materials,radius,constraints):
 p=voxels[:,:3];dominant=np.abs(p).argmax(axis=1);row=np.arange(len(p));maximum=np.maximum(1,np.abs(p[row,dominant]));n=world['subdivisions']
 face=dominant*2+(p[row,dominant]<0);a=np.minimum(n-1,np.maximum(0,((p[row,(dominant+1)%3]/maximum+1)*n/2).astype(int)));b=np.minimum(n-1,np.maximum(0,((p[row,(dominant+2)%3]/maximum+1)*n/2).astype(int)));owners=face*n*n+b*n+a
 packed=np.column_stack([voxels,owners]);metrics={'seconds':0,'workers':0,'built_regions':sum(r.get('detail_done',False) for r in world['regions']),'total_regions':world.get('task_count',len(world['regions'])),'source':'local-model','neighbor_references':0,**world.get('metrics',{}),'voxels':len(voxels),'features':sum(len(r['features']) for r in world['regions']),'biomes':len(materials),'geometry_sha256':hashlib.sha256(packed.tobytes()).hexdigest(),'geography':geography(voxels,materials,constraints)}
 return {**world,'version':4,'radius':radius,'metrics':metrics,'palette':[m['color'] for m in materials],'materials':[m['name'] for m in materials],'material_emission':[m.get('emission',0) for m in materials],'voxels':packed.tolist()}


def surface_delta(before,after,materials,radius):
 """Exposed voxel changes at a stated sampling resolution, not a quality score."""
 a={tuple(v[:3]):int(v[3]) for v in before};b={tuple(v[:3]):int(v[3]) for v in after};common=a.keys()&b.keys()
 return dict(radius=radius,added=len(b.keys()-a.keys()),removed=len(a.keys()-b.keys()),recolored=sum(a[k]!=b[k] for k in common),before_voxels=len(a),after_voxels=len(b),material_voxels={m['name']:sum(v==i for v in b.values()) for i,m in enumerate(materials)},limitations='Exposed voxels, not camera-visible pixels. Coarse sampling can miss small features; changes are not a quality score.')
