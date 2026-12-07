"""Executed only inside bubblewrap. Arbitrary model code sees /work and /output."""
import json,math,resource,sys,types
from pathlib import Path
import numpy as np
NO_SURFACE='Generator produced no surface'
BOUNDARY=' occupied boundary voxels: the function must actually return empty density outside the intended object. Geometry reaches the execution envelope. Input coordinates are NORMALIZED: nominal planet radius is 1.0, not the voxel resolution. Zero/negative density is empty; positive is solid. Leave empty space at every execution-cube boundary.'
resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
config=json.loads(Path('/work/config.json').read_text());radius=config['radius'];extent=config['extent']
cpu=int(config.get('cpu_seconds',240));resource.setrlimit(resource.RLIMIT_CPU,(cpu,cpu+5))
ctx=config['context'];ctx['materials']={m['name']:i for i,m in enumerate(config['materials'])}
if Path('/work/foundation.py').exists():
 foundation=types.ModuleType('foundation');foundation.__dict__.update(np=np,math=math)
 exec(compile(Path('/work/foundation.py').read_text(),'foundation.py','exec'),foundation.__dict__);sys.modules['foundation']=foundation
 from foundation_contract import validate
 report=validate(foundation);Path('/output/foundation-checks.json').write_text(json.dumps(report));geom=foundation
else:
 import geometry_primitives as geom
 foundation=geom
shared=types.ModuleType('shared');shared.__dict__.update(np=np,math=math,geom=geom,foundation=foundation);exec(compile(Path('/work/shared.py').read_text(),'shared.py','exec'),shared.__dict__)
sys.modules['shared']=shared
planet_map=None
if Path('/work/map.py').exists():
 planet_map=types.ModuleType('planet_map');planet_map.__dict__.update(np=np,math=math,geom=geom,foundation=foundation,shared=shared)
 exec(compile(Path('/work/map.py').read_text(),'map.py','exec'),planet_map.__dict__);sys.modules['planet_map']=planet_map
shared.planet_map=planet_map  # shared helpers may query the agreed map (it loads after shared)
if config.get('mode')=='map':
 # Sample terrain(directions, ctx) -> (elevation, material) on an equirectangular grid; no voxels.
 if planet_map is None or not callable(getattr(planet_map,'terrain',None)):raise ValueError('map.py must define terrain(d, ctx) returning (elevation, material)')
 def terrain(d):
  e,m=planet_map.terrain(d,ctx);e=np.broadcast_to(np.asarray(e,dtype=np.float64),(len(d),)).copy();m=np.broadcast_to(np.asarray(m),(len(d),)).astype(np.int64)
  if not np.isfinite(e).all():raise ValueError('terrain() returned non-finite elevation')
  if ((m<0)|(m>=len(config['materials']))).any():raise ValueError('terrain() returned material indices outside the palette')
  return e,m
 rows=int(config['map_rows']);cols=2*rows
 lat=np.radians(-90+(np.arange(rows)+.5)*180/rows);lon=np.radians(-180+(np.arange(cols)+.5)*360/cols)
 LAT,LON=np.meshgrid(lat,lon,indexing='ij');d=np.stack([np.cos(LAT)*np.cos(LON),np.sin(LAT),np.cos(LAT)*np.sin(LON)],-1).reshape(-1,3)
 e,m=terrain(d)
 probe=d[np.random.default_rng(5).permutation(len(d))[:2000]];a=terrain(probe);b=terrain(probe[::-1]);c=terrain(probe[:600])
 if not (np.array_equal(a[0],b[0][::-1]) and np.array_equal(a[1],b[1][::-1]) and np.array_equal(a[0][:600],c[0]) and np.array_equal(a[1][:600],c[1])):
  raise ValueError('terrain() is not a deterministic function of direction: reordered or smaller batches give different results. Avoid unseeded random numbers, state between calls, and normalizing by batch min/max/mean.')
 np.save('/output/map-elevation.npy',e.reshape(rows,cols));np.save('/output/map-material.npy',m.reshape(rows,cols).astype(np.int16));sys.exit(0)
ns={'np':np,'math':math,'shared':shared,'geom':geom,'foundation':foundation,'planet_map':planet_map};exec(compile(Path('/work/base.py').read_text(),'base.py','exec'),ns);base=ns['base']
modules=[]
for filename in config['modules']:
 scope={'np':np,'math':math,'shared':shared,'geom':geom,'foundation':foundation,'planet_map':planet_map};exec(compile(Path('/work/'+filename).read_text(),filename,'exec'),scope);modules.append(scope['apply'])
stats={name:dict(points_density_changed=0,sign_flips_to_solid=0,sign_flips_to_empty=0,solid_points_material_changed=0,made_solid_beyond_r1_25=0) for name in config['modules']}
stats['base.py']=dict(solid_beyond_r1_25=0)
def sample(p,track=False,raw=False):
 d,m=base(p,ctx)
 d=np.broadcast_to(np.asarray(d,dtype=np.float32),(len(p),)).copy();m=np.broadcast_to(np.asarray(m,dtype=np.int16),(len(p),)).copy()
 far=np.linalg.norm(p,axis=1)>1.25
 if track:stats['base.py']['solid_beyond_r1_25']+=int(((d>0)&far).sum())
 for name,apply in zip(config['modules'],modules):
  d0,m0=d,m
  d,m=apply(p,d.copy(),m.copy(),ctx)  # copies: in-place edits must not hide the before state
  d=np.broadcast_to(np.asarray(d,dtype=np.float32),(len(p),)).copy();m=np.broadcast_to(np.asarray(m,dtype=np.int16),(len(p),)).copy()
  if track:
   s_=stats[name];s_['points_density_changed']+=int((d!=d0).sum());s_['sign_flips_to_solid']+=int(((d>0)&~(d0>0)).sum());s_['sign_flips_to_empty']+=int(((d0>0)&~(d>0)).sum());s_['solid_points_material_changed']+=int(((m!=m0)&(d>0)).sum());s_['made_solid_beyond_r1_25']+=int(((d>0)&~(d0>0)&far).sum())
 if not np.isfinite(d).all():raise ValueError('Nonfinite density')
 if ((m<0)|(m>=len(config['materials']))).any():raise ValueError('Material indices outside palette')
 return (d if raw else d>0),m
if Path('/work/foundation.py').exists():
 # Catch the observed occupancy/distance mismatch before launching workers.
 probe=np.random.default_rng(174).uniform(-extent,extent,(1024,3))
 probe_d=np.asarray(base(probe,ctx)[0])
 if np.isfinite(probe_d).all() and np.unique(probe_d).size<=2:
  raise ValueError('Base field appears binary/constant. Return continuous signed distances in planet-radius units, not occupancy; worker distance offsets cannot carve a binary field.')
# Generators must be pure functions of coordinates: same result regardless of call order or batch size.
_rng=np.random.default_rng(91);_dirs=_rng.normal(size=(1536,3));_dirs/=np.linalg.norm(_dirs,axis=1,keepdims=True)
_probe=np.vstack([_rng.uniform(-extent,extent,(512,3)),_dirs*_rng.uniform(.85,1.2,(1536,1))]).astype(np.float32)
_a=sample(_probe,raw=True);_b=sample(_probe[::-1],raw=True);_c=sample(_probe[:700],raw=True)
if not (np.array_equal(_a[0],_b[0][::-1]) and np.array_equal(_a[1],_b[1][::-1]) and np.array_equal(_a[0][:700],_c[0]) and np.array_equal(_a[1][:700],_c[1])):
 raise ValueError('Generator output is not a deterministic function of coordinates: repeated, reordered or smaller batches give different results. Avoid unseeded random numbers, state kept between calls, and normalizing by batch statistics (min/max/mean of the current points).')
for _s in stats.values():
 for _k in _s:_s[_k]=0
bound=math.ceil(radius*extent);axis=np.arange(-bound,bound+1,dtype=np.float32)
xx,yy=np.meshgrid(axis,axis,indexing='ij');xy=np.column_stack([xx.ravel(),yy.ravel()]);shape=xx.shape
# A fixed coordinate lattice makes independently authored pieces meet exactly.
def far_report():
 culprits={k:v.get('made_solid_beyond_r1_25',v.get('solid_beyond_r1_25',0)) for k,v in stats.items()}
 culprits={k:v for k,v in culprits.items() if v}
 return ('Sampled points made solid beyond radius 1.25, by source: '+json.dumps(culprits)+'. Bound your solids radially, e.g. only raise terrain where r is close to 1.') if culprits else ''
def slab(z,track=True):
 p=np.column_stack([xy,np.full(len(xy),z,np.float32)])/radius
 occupied,mat=sample(p,track);return occupied.reshape(shape),mat.reshape(shape)
# A chunk owns z in [z_lo,z_hi]; neighbour slabs outside it are sampled only to decide exposure.
z_lo,z_hi=config.get('z_range') or (-bound,bound);chunked='z_range' in config
empty=np.zeros(shape,bool)
prev=slab(z_lo-1,False)[0] if z_lo>-bound else empty;cur,material=slab(z_lo);blocks=[];count=0;boundary=0
for z in range(z_lo,z_hi+1):
 nxt,nextmat=slab(z+1,z+1<=z_hi) if z<bound else (empty,None)
 inside=cur&prev&nxt
 inside[1:,:]&=cur[:-1,:];inside[:-1,:]&=cur[1:,:];inside[:,1:]&=cur[:,:-1];inside[:,:-1]&=cur[:,1:]
 inside[[0,-1],:]=False;inside[:,[0,-1]]=False
 i,j=np.where(cur&~inside)
 if len(i):
  xyz=np.column_stack([axis[i],axis[j],np.full(len(i),z)]).astype(np.int16)
  boundary+=int((np.abs(xyz).max(axis=1)>=bound).sum());blocks.append(np.column_stack([xyz,material[i,j]]).astype(np.int16));count+=len(i)
  if count>config['max_voxels']:raise ValueError('Surface exceeds the configured output voxel limit; simplify fine structures')
 prev,cur,material=cur,nxt,nextmat
Path('/output/module-stats.json').write_text(json.dumps(stats))
if chunked:
 # The host aggregates chunks and applies the whole-world checks below.
 Path('/output/chunk.json').write_text(json.dumps(dict(boundary=boundary,count=count)))
 np.save('/output/voxels.npy',np.concatenate(blocks) if blocks else np.zeros((0,4),np.int16),allow_pickle=False);sys.exit(0)
if not blocks:raise ValueError(NO_SURFACE)
if boundary:raise ValueError(str(boundary)+BOUNDARY+' '+far_report())
np.save('/output/voxels.npy',np.concatenate(blocks),allow_pickle=False)
