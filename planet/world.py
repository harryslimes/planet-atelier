"""World-space terrain recipes and an actual cubic voxel surface compiler."""
import copy
import hashlib
import json
import math
from pathlib import Path

BIOMES = ['forest', 'grassland', 'desert', 'tundra', 'volcanic', 'wetland']
KINDS = ['mountain', 'basin', 'plateau', 'crater']
COLORS = {'ocean': [25, 101, 146], 'shore': [220, 195, 132],
          'forest': [53, 114, 73], 'grassland': [111, 150, 77],
          'desert': [198, 148, 89], 'tundra': [171, 197, 191],
          'volcanic': [101, 86, 87], 'wetland': [65, 132, 117],
          'snow': [223, 235, 233], 'rock': [127, 134, 133], 'shallow_ocean': [36, 147, 167]}


def direction(face, u, v):
    axis = face // 2
    p = [0., 0., 0.]
    p[axis] = 1. if face % 2 == 0 else -1.
    p[(axis + 1) % 3] = u
    p[(axis + 2) % 3] = v
    n = math.sqrt(sum(x*x for x in p))
    return [x/n for x in p]


def locate(p, n):
    axis = max(range(3), key=lambda k: abs(p[k]))
    face = axis * 2 + (p[axis] < 0)
    m = abs(p[axis])
    i = min(n-1, max(0, int((p[(axis+1)%3]/m + 1)*n/2)))
    j = min(n-1, max(0, int((p[(axis+2)%3]/m + 1)*n/2)))
    return int(face*n*n + j*n + i)


def regions(n):
    result = []
    for face in range(6):
        for j in range(n):
            for i in range(n):
                u, v = -1+(i+.5)*2/n, -1+(j+.5)*2/n
                adjacent = set()
                for du, dv in [(-1,0),(1,0),(0,-1),(0,1)]:
                    adjacent.add(locate(direction(face, u+du*(1/n+1e-5), v+dv*(1/n+1e-5)), n))
                rid = face*n*n+j*n+i
                adjacent.discard(rid)
                result.append(dict(id=rid, face=face, i=i, j=j, center=direction(face,u,v),
                                   neighbors=sorted(adjacent), features=[], note='', references=[]))
    return result


def make_world(seed=17, subdivisions=2, radius=40):
    return dict(version=1, seed=seed, subdivisions=subdivisions, radius=radius,
                title='Uncharted world', brief='A temperate world with connected terrain and varied biomes.',
                regions=regions(subdivisions), status='waiting', metrics={})


def validate_edit(world, rid, edit, snapshot):
    if not isinstance(edit, dict):
        raise ValueError('edit must be an object')
    features = edit.get('features')
    if not isinstance(features, list) or not 1 <= len(features) <= 4:
        raise ValueError('provide 1 to 4 features')
    region = world['regions'][rid]
    clean = []
    for f in features:
        if not isinstance(f, dict):
            raise ValueError('feature must be an object')
        kind, biome = f.get('kind'), f.get('biome')
        if kind not in KINDS or biome not in BIOMES:
            raise ValueError(f'kind in {KINDS}; biome in {BIOMES}')
        numbers = []
        for key in ('u','v','width','height'):
            x = f.get(key)
            if isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x):
                raise ValueError(f'{key} must be a finite number')
            numbers.append(float(x))
        u,v,width,height = numbers
        if not (0 <= u <= 1 and 0 <= v <= 1 and .08 <= width <= .65 and -5 <= height <= 7):
            raise ValueError('u,v: 0..1; width: 0.08..0.65 radians; height: -5..7 voxels at radius 40')
        if kind == 'basin' and height > 0:
            raise ValueError('basin height must be <= 0')
        name = f.get('name')
        if not isinstance(name,str) or not 1 <= len(name) <= 70:
            raise ValueError('name must be 1..70 characters')
        n = world['subdivisions']
        center = direction(region['face'], -1+(region['i']+u)*2/n, -1+(region['j']+v)*2/n)
        clean.append(dict(name=name, kind=kind, biome=biome, u=u,v=v,width=width,height=height,center=center))
    refs = edit.get('references', [])
    if not isinstance(refs,list) or any(type(x) is not int or x not in region['neighbors'] for x in refs):
        raise ValueError('references must contain adjacent region IDs')
    if any(not snapshot['regions'][x]['features'] for x in refs):
        raise ValueError('only reference a neighbor with published features')
    note = edit.get('note','')
    if not isinstance(note,str) or len(note)>800:
        raise ValueError('note must be at most 800 characters')
    return dict(features=clean, references=sorted(set(refs)), note=note)


def atomic_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(obj, separators=(',',':'), allow_nan=False))
    temp.replace(path)


def coordination_metrics(world):
    """Conservative spatial proxy: cited neighbor has overlapping same-biome support.

    This does not establish rivers connect, or that a planet is aesthetically coherent.
    """
    cited = supported = 0
    for region in world['regions']:
        for other in region['references']:
            cited += 1
            if any(a['biome']==b['biome'] and
                   math.acos(max(-1,min(1,sum(x*y for x,y in zip(a['center'],b['center'])))))
                   < (a['width']+b['width'])*.85
                   for a in region['features'] for b in world['regions'][other]['features']):
                supported += 1
    features=[f for r in world['regions'] for f in r['features']]
    return dict(cited_neighbor_links=cited, spatially_supported_links=supported,
                unsupported_links=cited-supported, unique_feature_names=len({f['name'] for f in features}))


def compile_world(world, output):
    # NumPy is used only for deterministic geometry compilation, never for inference.
    import numpy as np
    r = world['radius']
    limit = math.ceil(r*1.32+3)
    size = 2*limit+1
    coords = np.indices((size,size,size), dtype=np.float32).reshape(3,-1).T-limit
    distance = np.linalg.norm(coords,axis=1)
    p = coords/np.maximum(distance[:,None],1)
    x,y,z = p.T
    phase = world['seed']*.731
    if world.get('geography'):
        from geography import terrain_field
        shell=(distance>=r-2)&(distance<=r*1.17+1)
        terrain=np.full(len(p),r,dtype=np.float32)
        biome=np.zeros(len(p),dtype=np.int8)
        terrain[shell],biome[shell],_,_=terrain_field(world,p[shell])
        sea=r
    else:
        terrain = r + (np.sin(5*x+phase)*np.cos(4*z-phase)+.6*np.sin(6*y+2*z+phase))*r*.045
        influence = np.zeros(len(p),dtype=np.float32)
        biome = np.full(len(p), BIOMES.index('grassland'),dtype=np.int8)
        biome[np.abs(y)>.75] = BIOMES.index('tundra')
        biome[(np.abs(y)<.3)&(np.sin(x*6+phase)>.25)] = BIOMES.index('desert')
        biome[(np.abs(y)<.65)&(np.sin(z*8+phase)>.1)] = BIOMES.index('forest')
        for region in world['regions']:
            for f in region['features']:
                c=f['center']
                dot = x*c[0]+y*c[1]+z*c[2]
                # Compact smooth kernel, no clipping to region boundary.
                t = np.clip((dot-math.cos(f['width']))/(1-math.cos(f['width'])),0,1)
                weight = t*t*(3-2*t)
                shape = weight
                if f['kind']=='crater':
                    shape = 4*weight*(1-weight)-.8*weight
                elif f['kind']=='plateau':
                    shape = np.minimum(1,weight*2)
                terrain += shape*f['height']*r/40
                mask = weight>influence
                biome[mask] = BIOMES.index(f['biome'])
                influence[mask] = weight[mask]
        terrain = np.clip(terrain, r*.78, r*1.25)
        sea = r-.5*r/40
    occupied = (distance<=np.maximum(terrain,sea)).reshape((size,)*3)
    interior = occupied.copy()
    for axis in range(3):
        interior &= np.roll(occupied,1,axis=axis)&np.roll(occupied,-1,axis=axis)
    surface = (occupied & ~interior).ravel()
    q = coords[surface].astype(np.int16)
    d=distance[surface]; h=terrain[surface]; b=biome[surface]; normals=p[surface]
    names=list(COLORS)
    if world.get('geography'):
        from geography import material_indices
        material=material_indices(world,normals,h,b,names)
    else:
        material=np.array([names.index(BIOMES[int(k)]) for k in b],dtype=np.int8)
        material[d>h+.25]=names.index('ocean')
        material[(h>=sea-.25)&(h<sea+1)&(d<=h+.25)]=names.index('shore')
        material[(h>r+2.8*r/40)&(d<=h+.25)]=names.index('rock')
        material[((h>r+4.3*r/40)|(np.abs(normals[:,1])>.92))&(d<=h+.25)]=names.index('snow')
    owners = np.array([locate(point,world['subdivisions']) for point in q],dtype=np.int16)
    # Each voxel has one unique integer position; the renderer instances actual cubes.
    voxels=np.column_stack([q,material,owners]).tolist()
    metrics=copy.deepcopy(world['metrics'])
    metrics.update(voxels=len(voxels), built_regions=sum(bool(a['features']) for a in world['regions']),
        total_regions=len(world['regions']), features=sum(len(a['features']) for a in world['regions']),
        neighbor_references=sum(len(a['references']) for a in world['regions']),
        biomes=len({f['biome'] for a in world['regions'] for f in a['features']}),
        geometry_sha256=hashlib.sha256(json.dumps(voxels,separators=(',',':')).encode()).hexdigest())
    if world.get('geography'):
        from geography import measurements
        metrics['geography']=measurements(world)
    artifact={**world,'metrics':metrics,'palette':[COLORS[k] for k in names],
              'materials':names,'voxels':voxels}
    atomic_json(output,artifact)
    return metrics


def connection_hints(world,rid):
    """Offer local coordinates that can actually overlap a neighbor feature."""
    r=world['regions'][rid];n=world['subdivisions'];hints=[]
    for neighbor in r['neighbors']:
        for f in world['regions'][neighbor]['features']:
            best=None
            for u in [.04,.25,.5,.75,.96]:
                for v in [.04,.25,.5,.75,.96]:
                    center=direction(r['face'],-1+(r['i']+u)*2/n,-1+(r['j']+v)*2/n)
                    distance=math.acos(max(-1,min(1,sum(a*b for a,b in zip(center,f['center'])))))
                    if best is None or distance<best[0]:best=(distance,u,v)
            d,u,v=best;width=max(.12,d/.85-f['width']+.06)
            if width<=.65:
                hints.append((d,dict(neighbor=neighbor,connect_to=f['name'],u=u,v=v,width=round(width,3),
                                     height=f['height'],kind=f['kind'],biome=f['biome'])))
    return [h for _,h in sorted(hints,key=lambda x:x[0])[:2]]


def supported_references(world,rid,edit):
    return [other for other in edit['references'] if any(a['biome']==b['biome'] and
        math.acos(max(-1,min(1,sum(x*y for x,y in zip(a['center'],b['center']))))) < (a['width']+b['width'])*.85
        for a in edit['features'] for b in world['regions'][other]['features'])]
