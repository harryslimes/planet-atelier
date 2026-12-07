"""Generic planet measurements and agent-authored requirement checks.

Measurements describe what is actually on the compiled voxel surface. They are
not quality scores and encode no world rules; agents choose which to assert.
"""
import math
from collections import deque
import numpy as np

METRICS_DOC='''MEASUREMENT API (host-computed from the compiled voxels; used by requirement checks).
Metric paths are dotted keys; material names are your palette names. Fractions are area-weighted over the sphere (0..1). Elevations are outermost-surface radius in planet-radius units (1.0 = nominal radius).
  ocean_fraction, land_fraction                      (ocean = materials flagged ocean=true)
  surface_fraction.<material>                        visible area fraction of that material
  landmasses.major_count                             connected land areas >= 0.5% of the sphere
  landmasses.count                                   all connected land areas
  landmasses.sizes.<i>                               area fraction of i-th largest landmass (0-based)
  landmasses.largest                                 (diagnostic) up to 12 landmasses with area, centroid lat/lon degrees, longitude span, top materials; merged regions show as one entry
  relief.p5, relief.p50, relief.p95, relief.range    whole-surface elevation percentiles; range = p95-p5
  relief.land_p5, relief.land_p95, relief.land_range land-only elevation percentiles
  relief.max                                         highest outermost surface point
  structure.pieces                                   separate solid pieces (26-connected exposed voxels, >= 8 voxels)
  structure.detached_fraction                        fraction of exposed voxels NOT connected to the largest (main) body
  material_elevation.<material>                      median elevation where that material is visible
  material_patches.<material>.count                  connected patches of that material >= 0.1% of sphere
  material_patches.<material>.largest                area fraction of its largest patch
  latitude_bands.<band>.<material>                   fraction of that band; bands: 90N-60N 60N-30N 30N-0 0-30S 30S-60S 60S-90S
Landmass and material metrics use the OUTERMOST voxel in each direction, so floating or overhanging solids count as surface; check structure.* too. Measured on an angular grid; resolution is reported and small features can be missed at coarse radii.
'''
BANDS=['90N-60N','60N-30N','30N-0','0-30S','30S-60S','60S-90S']
OPS={'==':lambda a,b:a==b,'!=':lambda a,b:a!=b,'>=':lambda a,b:a>=b,'<=':lambda a,b:a<=b,'>':lambda a,b:a>b,'<':lambda a,b:a<b,
     'between':lambda a,b:b[0]<=a<=b[1]}
ROOTS={'structure','ocean_fraction','land_fraction','surface_fraction','landmasses','relief','material_elevation','material_patches','latitude_bands'}


def _components(mask,weights):
 rows,cols=mask.shape;seen=np.zeros_like(mask);out=[]
 for a,b in zip(*np.where(mask)):
  if seen[a,b]:continue
  q=deque([(a,b)]);seen[a,b]=True;area=0.;cells=[]
  while q:
   i,j=q.popleft();area+=weights[i,j];cells.append((i,j))
   for ni,nj in ((i-1,j),(i+1,j),(i,(j-1)%cols),(i,(j+1)%cols)):
    if 0<=ni<rows and mask[ni,nj] and not seen[ni,nj]:seen[ni,nj]=True;q.append((ni,nj))
  out.append((area,cells))
 out.sort(key=lambda c:-c[0]);return out


def structure(voxels):
 """26-connected pieces of the exposed voxel set; the largest is the main body."""
 keys={tuple(v) for v in np.asarray(voxels)[:,:3].tolist()};seen=set();sizes=[]
 offsets=[(a,b,c) for a in (-1,0,1) for b in (-1,0,1) for c in (-1,0,1) if (a,b,c)!=(0,0,0)]
 for start in keys:
  if start in seen:continue
  seen.add(start);stack=[start];n=0
  while stack:
   x,y,z=stack.pop();n+=1
   for a,b,c in offsets:
    q=(x+a,y+b,z+c)
    if q in keys and q not in seen:seen.add(q);stack.append(q)
  sizes.append(n)
 sizes.sort(reverse=True);total=max(1,sum(sizes))
 return dict(pieces=sum(n>=8 for n in sizes),detached_fraction=round(1-sizes[0]/total,4) if sizes else 0.,main_body_voxels=sizes[0] if sizes else 0)


def surface_grid(voxels,radius):
 """Outermost material and elevation per lat/lon cell, with small gaps filled."""
 p=voxels[:,:3].astype(float);r=np.linalg.norm(p,axis=1);keep=r>0;p,r,mat=p[keep],r[keep],voxels[keep,3].astype(int)
 rows=int(min(90,max(24,2*radius)));cols=rows*2
 lon=np.arctan2(p[:,2],p[:,0]);lat=np.arcsin(np.clip(p[:,1]/r,-1,1))
 x=np.floor((lon+math.pi)/(2*math.pi)*cols).astype(int)%cols;y=np.minimum(rows-1,np.floor((lat+math.pi/2)/math.pi*rows).astype(int));idx=y*cols+x
 order=np.argsort(r);grid=np.full(rows*cols,-1,int);elev=np.full(rows*cols,np.nan)
 grid[idx[order]]=mat[order];elev[idx[order]]=r[order]/radius
 grid=grid.reshape(rows,cols);elev=elev.reshape(rows,cols)
 for _ in range(6):
  for axis,shift in ((1,1),(1,-1),(0,1),(0,-1)):
   ng=np.roll(grid,shift,axis);ne=np.roll(elev,shift,axis);empty=grid<0;grid=np.where(empty,ng,grid);elev=np.where(empty,ne,elev)
 weights=np.cos((np.arange(rows)+.5)*math.pi/rows-math.pi/2)[:,None]*np.ones((1,cols));weights/=weights.sum()
 return grid,elev,weights


def map_grid(elevation,material):
 """A painted map (row 0 south, column 0 at longitude -180) as the same grid measure() uses. Water is flat at radius 1."""
 rows,cols=elevation.shape
 w=np.cos((np.arange(rows)+.5)*math.pi/rows-math.pi/2)[:,None]*np.ones((1,cols));w/=w.sum()
 return material.astype(int),1.0+np.maximum(elevation,0.0),w


def measure_map(elevation,material,materials):
 return measure_grid(*map_grid(elevation,material),materials,dict(radius=None,grid=list(elevation.shape),source='map'),dict(pieces=1,detached_fraction=0.,main_body_voxels=None))


def measure(voxels,materials,radius):
 grid,elev,w=surface_grid(np.asarray(voxels),radius)
 return measure_grid(grid,elev,w,materials,dict(radius=int(radius),grid=[int(grid.shape[0]),int(grid.shape[1])]),structure(voxels))


def measure_grid(grid,elev,w,materials,resolution,structure_info):
 rows=grid.shape[0];names=[m['name'] for m in materials]
 ocean=np.isin(grid,[i for i,m in enumerate(materials) if m.get('ocean')]);land=(grid>=0)&~ocean
 def pct(values,weights,q):
  if not len(values):return None
  o=np.argsort(values);c=np.cumsum(weights[o]);c/=c[-1];return float(values[o][min(len(o)-1,np.searchsorted(c,q))])
 valid=~np.isnan(elev)&(grid>=0)
 ev,ew=elev[valid],w[valid];lv,lw=elev[valid&land],w[valid&land]
 relief=dict(p5=pct(ev,ew,.05),p50=pct(ev,ew,.5),p95=pct(ev,ew,.95),land_p5=pct(lv,lw,.05),land_p95=pct(lv,lw,.95))
 relief['max']=float(np.nanmax(elev)) if valid.any() else None
 relief['range']=None if relief['p5'] is None else relief['p95']-relief['p5']
 relief['land_range']=None if relief['land_p5'] is None else relief['land_p95']-relief['land_p5']
 comps=_components(land,w)
 lat_centers=-90+(np.arange(rows)+.5)*180/rows  # grid row 0 is the south pole
 lm=[]
 for area,cells in comps[:12]:
  ii=np.array([c[0] for c in cells]);jj=np.array([c[1] for c in cells]);cw=w[ii,jj]
  counts={names[k]:round(float(cw[grid[ii,jj]==k].sum()/cw.sum()),3) for k in np.unique(grid[ii,jj])}
  lon_c=-180+(jj+.5)*360/grid.shape[1];lon=math.degrees(math.atan2((np.sin(np.radians(lon_c))*cw).sum(),(np.cos(np.radians(lon_c))*cw).sum()))
  lm.append(dict(area=round(float(area),4),lat=round(float((lat_centers[ii]*cw).sum()/cw.sum()),1),lon=round(lon,1),lon_span_degrees=round(float(len(np.unique(jj))*360/grid.shape[1]),1),materials=dict(sorted(counts.items(),key=lambda kv:-kv[1])[:5])))
 surface={n:float(w[grid==i].sum()) for i,n in enumerate(names)}
 patches={};elevation={}
 for i,n in enumerate(names):
  mask=grid==i
  if not mask.any():patches[n]=dict(count=0,largest=0.);elevation[n]=None;continue
  pc=[a for a,_ in _components(mask,w)];patches[n]=dict(count=int(sum(a>=.001 for a in pc)),largest=float(pc[0]))
  elevation[n]=pct(elev[mask&valid],w[mask&valid],.5)
 bands={}
 edges=np.linspace(90,-90,7)
 for k,name in enumerate(BANDS):
  sel=(lat_centers<=edges[k])&(lat_centers>edges[k+1]);bw=w[sel];bg=grid[sel];tot=bw.sum()
  bands[name]={n:round(float(bw[bg==i].sum()/tot),4) for i,n in enumerate(names) if (bg==i).any()}
 return dict(resolution=resolution,ocean_fraction=float(w[ocean].sum()),land_fraction=float(w[land].sum()),surface_fraction=surface,
  landmasses=dict(major_count=int(sum(a>=.005 for a,_ in comps)),count=len(comps),sizes=[round(float(a),4) for a,_ in comps[:16]],largest=lm),
  relief=relief,structure=structure_info,material_elevation=elevation,material_patches=patches,latitude_bands=bands)


def lookup(m,path):
 node=m
 for part in str(path).split('.'):
  if isinstance(node,dict) and part in node:node=node[part]
  elif isinstance(node,list) and part.isdigit() and int(part)<len(node):node=node[int(part)]
  else:raise KeyError(path)
 return node


def validate_requirements(reqs):
 if not isinstance(reqs,list) or not 1<=len(reqs)<=32:raise ValueError('Provide 1..32 requirement checks translating the user prompt into measurable assertions')
 for r in reqs:
  if not isinstance(r,dict) or not isinstance(r.get('requirement'),str) or not isinstance(r.get('metric'),str):raise ValueError('Each requirement needs requirement text and a metric path')
  if r['metric'].split('.')[0] not in ROOTS:raise ValueError('Unknown metric root in '+r['metric']+'; see MEASUREMENT API')
  if r.get('op') not in OPS:raise ValueError('op must be one of '+', '.join(OPS))
  v=r.get('value')
  if r['op']=='between':
   if not (isinstance(v,list) and len(v)==2 and all(type(x) in (int,float) for x in v)):raise ValueError('between takes [low,high]')
  elif type(v) not in (int,float):raise ValueError('Requirement value must be a number')
  if r.get('stage','final') not in ('base','final'):raise ValueError('stage is base or final')
  r.setdefault('stage','final')
 return reqs


def evaluate(reqs,m,stage=None):
 out=[]
 for r in reqs:
  if stage=='base' and r.get('stage')!='base':continue
  try:actual=lookup(m,r['metric']);passed=actual is not None and bool(OPS[r['op']](actual,r['value']))
  except (KeyError,TypeError):actual=None;passed=False
  out.append(dict(requirement=r['requirement'],metric=r['metric'],op=r['op'],value=r['value'],stage=r.get('stage','final'),actual=actual if not isinstance(actual,float) else round(actual,4),passed=passed))
 return out


def summary(m):
 """Compact measurement view for agent context."""
 top=lambda d,k=8:dict(sorted(((a,round(b,4)) for a,b in d.items() if b),key=lambda kv:-kv[1])[:k])
 return dict(resolution=m['resolution'],ocean_fraction=round(m['ocean_fraction'],4),land_fraction=round(m['land_fraction'],4),surface_fraction=top(m['surface_fraction'],12),
  landmasses=m['landmasses'],structure=m['structure'],relief={k:None if v is None else round(v,4) for k,v in m['relief'].items()})
