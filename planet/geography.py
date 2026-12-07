"""Version 2 global geography, bounded regional detail and area-weighted acceptance."""
import math
from collections import deque
import numpy as np
from world import BIOMES, direction

TARGETS={'ocean_fraction_min':.60,'ocean_fraction_max':.70,'major_landmasses':3,
         'nonpolar_snow_fraction_max':.05,'land_rock_snow_fraction_max':.35}


def validate_plan(value):
    if not isinstance(value,dict):raise ValueError('plan must be an object')
    cs=value.get('continents')
    if not isinstance(cs,list) or len(cs)!=3:raise ValueError('exactly three continents required')
    clean=[]
    for raw in cs:
        c=dict(raw)
        lon=c.get('longitude')
        if not isinstance(lon,bool) and isinstance(lon,(int,float)) and math.isfinite(lon):c['longitude']=(lon+180)%360-180
        if not isinstance(c.get('name'),str) or not 1<=len(c['name'])<=60:raise ValueError('continent name required')
        for key,lo,hi in [('longitude',-180,180),('latitude',-55,55),('width',.55,.85),('stretch',-.2,.2),('rotation',-180,180)]:
            v=c.get(key)
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:
                raise ValueError(f'{key} must be in {lo}..{hi}')
        if c.get('character') not in BIOMES:raise ValueError('character must be a supported land biome')
        lon,lat=map(math.radians,[c['longitude'],c['latitude']])
        clean.append({k:c[k] for k in ['name','longitude','latitude','width','stretch','rotation','character']}|{'center':[math.cos(lat)*math.sin(lon),math.sin(lat),math.cos(lat)*math.cos(lon)]})
    if not isinstance(value.get('brief'),str) or not value['brief'].strip():raise ValueError('brief must be nonempty text')
    for key,limit in [('title',60)]:
        if not isinstance(value.get(key),str) or not 1<=len(value[key])<=limit:raise ValueError(f'{key} requires 1..{limit} characters')
    return dict(continents=clean,targets=TARGETS.copy(),source='local-model',title=value['title'],brief=value['brief'])


def continental_field(world,p):
    """Signed angular distance inside agent-authored wavy elliptical continents."""
    fields=[]
    for c in world['geography']['continents']:
        center=np.asarray(c['center']);east=np.array([center[2],0,-center[0]]);east/=np.linalg.norm(east)
        north=np.cross(center,east)
        angle=np.arccos(np.clip((p[:,0]*center[0]+p[:,1]*center[1]+p[:,2]*center[2]),-1,1))
        bearing=np.arctan2((p[:,0]*north[0]+p[:,1]*north[1]+p[:,2]*north[2]),(p[:,0]*east[0]+p[:,1]*east[1]+p[:,2]*east[2]))-math.radians(c['rotation'])
        edge=c['width']*(1+c['stretch']*np.cos(2*bearing))
        # The same continuous coast function is shared by every region.
        edge+=.035*np.sin(5*bearing+c['longitude']*.03)+.018*np.sin(9*bearing-c['latitude']*.05)
        fields.append(edge-angle)
    fields=np.stack(fields)
    return fields.max(axis=0),fields.argmax(axis=0)


def terrain_field(world,p):
    r=world['radius'];signed,continent=continental_field(world,p)
    x,y,z=p.T;phase=world['seed']*.731
    base=r+r*.062*np.tanh(signed*7)
    detail=np.zeros(len(p));weights=np.zeros(len(p));influence=np.zeros(len(p))
    biome=np.array([BIOMES.index(c['character']) for c in world['geography']['continents']],dtype=np.int8)[continent]
    grass=biome==BIOMES.index('grassland')
    biome[grass&(np.abs(y)<.25)&(np.sin(z*9+phase)>.2)]=BIOMES.index('forest')
    biome[grass&(np.abs(y)>.3)&(np.abs(y)<.58)&(np.sin(x*7+z*4+phase)>.3)]=BIOMES.index('desert')
    biome[np.abs(y)>.78]=BIOMES.index('tundra')
    for region in world['regions']:
        for f in region['features']:
            c=f['center'];dot=x*c[0]+y*c[1]+z*c[2];t=np.clip((dot-math.cos(f['width']))/(1-math.cos(f['width'])),0,1)
            weight=t*t*(3-2*t);shape=weight
            if f['kind']=='crater':shape=4*weight*(1-weight)-.8*weight
            elif f['kind']=='plateau':shape=np.minimum(1,weight*2)
            detail+=shape*f['height'];weights+=np.abs(shape)
            # Broad relief cannot repaint the global climate; only a small core changes biome.
            color_width=min(f['width'],.18)
            color_t=np.clip((dot-math.cos(color_width))/(1-math.cos(color_width)),0,1)
            color_weight=color_t*color_t*(3-2*color_t)
            mask=(color_weight>influence)&(color_weight>.55);biome[mask]=BIOMES.index(f['biome']);influence[mask]=color_weight[mask]
    # Weighted blending bounds relief independently of agent/region count.
    detail=np.clip(detail/np.maximum(1,weights),-3,4)*r/40
    land=signed>=0;coast=np.clip(np.abs(signed)/.16,0,1)
    terrain=base+detail*coast
    # Local relief cannot erase continental outlines or turn seabeds into continents.
    terrain=np.where(land,np.maximum(terrain,r+(base-r)*.3),np.minimum(terrain,r-(r-base)*.3))
    return terrain,biome,signed,continent


def material_indices(world,p,h,b,names):
    r=world['radius'];land=h>=r
    mat=np.array([names.index(BIOMES[int(k)]) for k in b],dtype=np.int8)
    mat[~land]=names.index('ocean')
    mat[(~land)&(h>r-r*.018)]=names.index('shallow_ocean')
    mat[land&(h<r+r*.008)]=names.index('shore')
    mat[land&(h>r+r*.095)]=names.index('rock')
    mat[land&((h>r+r*.125)|(np.abs(p[:,1])>.91))]=names.index('snow')
    return mat


def sample_grid(nlat=120,nlon=240):
    lat=(np.arange(nlat)+.5)*math.pi/nlat-math.pi/2
    lon=(np.arange(nlon)+.5)*2*math.pi/nlon-math.pi
    lon,lat=np.meshgrid(lon,lat)
    p=np.stack([np.cos(lat)*np.sin(lon),np.sin(lat),np.cos(lat)*np.cos(lon)],axis=-1).reshape(-1,3)
    return p,np.cos(lat).ravel(),(nlat,nlon)


def measurements(world):
    from world import COLORS
    p,w,shape=sample_grid();h,b,signed,owners=terrain_field(world,p);names=list(COLORS)
    mat=material_indices(world,p,h,b,names);land=(h>=world['radius']);den=w.sum()
    # Geographic coverage uses equal longitude/latitude cells weighted by spherical area.
    seen=np.zeros(shape,dtype=bool);grid=land.reshape(shape);components=[]
    for a,bidx in zip(*np.where(grid)):
        if seen[a,bidx]:continue
        todo=deque([(a,bidx)]);seen[a,bidx]=True;area=0
        while todo:
            i,j=todo.popleft();area+=w[i*shape[1]+j]
            for ni,nj in [(i-1,j),(i+1,j),(i,(j-1)%shape[1]),(i,(j+1)%shape[1])]:
                if 0<=ni<shape[0] and grid[ni,nj] and not seen[ni,nj]:seen[ni,nj]=True;todo.append((ni,nj))
        components.append(float(area/den))
    ocean=float(w[~land].sum()/den);snow=mat==names.index('snow');rock=mat==names.index('rock');nonpolar=np.abs(p[:,1])<.8
    nonpolar_snow=float(w[snow&nonpolar].sum()/w[nonpolar].sum())
    harsh=float(w[land&(snow|rock)].sum()/max(1e-9,w[land].sum()))
    major=sum(a>.015 for a in components)
    characters=[]
    for i,c in enumerate(world['geography']['continents']):
        area=land&(owners==i)
        characters.append({'name':c['name'],'character':c['character'],'fraction_of_continent':float(w[area&(mat==names.index(c['character']))].sum()/max(1e-9,w[area].sum()))})
    checks={'ocean_coverage':.60<=ocean<=.70,'three_major_landmasses':major==3,
            'nonpolar_snow':nonpolar_snow<=.05,'land_color_diversity':harsh<=.35,'continent_characters':all(c['fraction_of_continent']>=.15 for c in characters)}
    return dict(continent_characters=characters,ocean_fraction=ocean,major_landmasses=major,landmass_area_fractions=sorted(components,reverse=True),
        nonpolar_snow_fraction=nonpolar_snow,land_rock_snow_fraction=harsh,
        material_area_fractions={name:float(w[mat==i].sum()/den) for i,name in enumerate(names)},
        checks=checks,passed=all(checks.values()),sampling='120x240 spherical grid, cosine latitude area weights',
        targets=TARGETS.copy())


def assignment(world,region):
    n=world['subdivisions'];pts=[];locations=[]
    for v in [.15,.5,.85]:
        for u in [.15,.5,.85]:
            pts.append(direction(region['face'],-1+(region['i']+u)*2/n,-1+(region['j']+v)*2/n));locations.append((u,v))
    p=np.array(pts);signed,which=continental_field(world,p);land=signed>=0
    fraction=float(land.mean());role='ocean' if fraction==0 else 'continental' if fraction==1 else 'coastal'
    return dict(role=role,land_sample_fraction=fraction,
        continents=[{'name':world['geography']['continents'][int(i)]['name'],'character':world['geography']['continents'][int(i)]['character']} for i in sorted(set(which[land]))],
        samples=[dict(u=u,v=v,surface='land' if s>=0 else 'ocean',coast_distance=round(float(s),3)) for (u,v),s in zip(locations,signed)],
        rules='Ocean stays ocean: build seabed basins/ridges. Coast positions are fixed. Land detail blends rather than sums; use lowlands and localized ridges. Snow is reserved for very high peaks and polar land.')
