"""Reusable v3 terrain tools, drainage and a bounded-memory cubic surface compiler."""
import copy,hashlib,heapq,json,math,time
from collections import Counter,deque
from pathlib import Path
import numpy as np
from geography import continental_field,sample_grid
from world import BIOMES,COLORS,atomic_json

PALETTE={**COLORS,'river':[37,133,175],'lake':[34,115,157],'sand':[202,169,108]}
KINDS=['ridge','valley','cliff','mesa','crater','dunes','bay','peninsula','island','beach','river','lake']

def unit(v):
    v=np.asarray(v,dtype=float);return (v/np.linalg.norm(v)).tolist()

def frame(center,span):
    c=np.array(center,dtype=float);east=np.cross([0,1,0],c)
    if np.linalg.norm(east)<.01:east=np.cross([0,0,1],c)
    east/=np.linalg.norm(east);north=np.cross(c,east)
    return dict(center=list(center),east=east.tolist(),north=north.tolist(),span=span)

def point(frame,uv):
    return unit(np.array(frame['center'])+frame['span']*(uv[0]*np.array(frame['east'])+uv[1]*np.array(frame['north'])))

def validate_features(job,data,known_ids):
    if not isinstance(data,dict) or not isinstance(data.get('features'),list) or len(data['features'])!=8:
        raise ValueError('Commit exactly 8 distinct features')
    result=[]
    for i,f in enumerate(data['features']):
        kind=f.get('kind');ps=f.get('points');width=f.get('width');height=f.get('height')
        if kind not in job['allowed_kinds']:raise ValueError('kind must be in '+str(job['allowed_kinds']))
        if not isinstance(ps,list) or not 1<=len(ps)<=5:raise ValueError('points must contain 1..5 [u,v] pairs')
        if kind in ['ridge','valley','cliff','peninsula','dunes'] and len(ps)<2:raise ValueError(kind+' needs at least two points')
        for uv in ps:
            if not isinstance(uv,list) or len(uv)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) or not -1<=x<=1 for x in uv):raise ValueError('each point is [u,v] in -1..1')
        if type(width) not in (int,float) or not .004<=width<=.08:raise ValueError('width .004.. .08 radians')
        if type(height) not in (int,float) or not .002<=height<=.045:raise ValueError('height .002.. .045 of planet radius, always positive')
        if f.get('biome') not in BIOMES:raise ValueError('unsupported biome')
        if not isinstance(f.get('name'),str) or not 1<=len(f['name'])<=70:raise ValueError('name required, <=70 characters')
        ref=f.get('connects_to','')
        if not isinstance(ref,str) or ref and ref not in known_ids:raise ValueError('connects_to must be an existing shared feature ID or empty')
        centers=[point(job['frame'],uv) for uv in ps]
        result.append(dict(id=f"{job['id']}-{i}",name=f['name'],kind=kind,points=ps,path=centers,center=centers[len(centers)//2],width=width,height=height,biome=f['biome'],connects_to=ref,level=job['level'],job=job['id'],region=job['region']))
    if len({f['kind'] for f in result})<4:raise ValueError('Use at least 4 different terrain kinds')
    return result


def distance_to_path(p,path):
    """Chord distance to a shared spherical polyline; continuous across tile edges."""
    best=np.full(len(p),np.inf,dtype=np.float32);along=np.zeros(len(p),dtype=np.float32)
    if len(path)==1:return np.linalg.norm(p-np.asarray(path[0]),axis=1),along
    for i,(a,b) in enumerate(zip(path,path[1:])):
        a=np.asarray(a);v=np.asarray(b)-a;t=np.clip(np.sum((p-a)*v,axis=1)/max(1e-9,float(v@v)),0,1)
        q=a+t[:,None]*v;q/=np.maximum(np.linalg.norm(q,axis=1)[:,None],1e-9)
        d=np.linalg.norm(p-q,axis=1);take=d<best;along[take]=(i+t[take])/(len(path)-1);best=np.minimum(best,d)
    return best,along


class Atlas:
    def __init__(self,world,nlat=512):
        self.world=world;self.nlat=nlat;self.nlon=nlat*2;self.shape=(nlat,self.nlon)
        self.p,self.area,_=sample_grid(nlat,self.nlon);self.p=self.p.astype(np.float32)
        self.signed,self.continent=continental_field(world,self.p)
        self.h=(1+.05*np.tanh(self.signed*7)).astype(np.float32)
        self.water=np.ones(len(self.h),dtype=np.float32)
        chars=np.array([list(PALETTE).index(c['character']) for c in world['geography']['continents']])
        self.mat=chars[self.continent].astype(np.int16);self.names=list(PALETTE)
        self.features=[f for r in world['regions'] for f in r['features']]
        self.audit=[];self.river_routes=[];self.candidates={}
    def indices(self,f):
        job=f['job']
        if job not in self.candidates:
            siblings=[v for v in self.features if v['job']==job]
            points=np.array([p for v in siblings for p in v['path']]);c=np.asarray(unit(points.mean(axis=0)))
            radius=max(np.arccos(np.clip(points@c,-1,1)))+max(v['width'] for v in siblings)*3+.015
            self.candidates[job]=np.flatnonzero(self.p@c>math.cos(min(radius,math.pi)))
        return self.candidates[job]
    def build(self):
        sea=1.;sums=np.zeros(len(self.h),np.float32);weights=np.zeros(len(self.h),np.float32)
        local_sums=np.zeros(len(self.h),np.float32);local_weights=np.zeros(len(self.h),np.float32)
        coastal=[];rivers=[]
        for f in self.features:
            if f['kind']=='river':rivers.append(f);continue
            idx=self.indices(f);d,t=distance_to_path(self.p[idx],f['path']);w=f['width'];a=f['height'];kind=f['kind']
            active=d<w*2.5
            idx=idx[active];d=d[active];t=t[active]
            if not len(idx):continue
            k=np.exp(-2*(d/w)**2);shape=k
            if kind=='ridge':shape=k*(.6+.4*np.cos(t*math.pi*7)**2)
            elif kind=='valley':shape=-k
            elif kind=='cliff':
                c=np.cross(f['path'][0],f['path'][-1]);c/=max(np.linalg.norm(c),1e-9)
                shape=np.tanh((self.p[idx]@c)/max(w*.12,.001))*k*.65
            elif kind=='mesa':shape=np.clip((1.3-d/w)*3,0,1)
            elif kind=='crater':shape=.7*np.exp(-((d/w-.85)/.22)**2)-np.exp(-3*(d/w)**2)
            elif kind=='dunes':shape=np.sin(d/w*math.pi*2+t*math.pi*2)*k*.75
            if kind in ['bay','peninsula','island','beach','lake']:coastal.append((f,idx,d,t,k));continue
            if f['level']=='continental':sums[idx]+=shape*a;weights[idx]+=np.abs(shape)
            else:local_sums[idx]+=shape*a;local_weights[idx]+=np.abs(shape)
            if kind in ['ridge','cliff','crater']:self.mat[idx[k>.65]]=self.names.index('rock')
            elif kind=='dunes':self.mat[idx[k>.2]]=self.names.index('sand')
            else:self.mat[idx[k>.7]]=self.names.index(f['biome'])
            self.audit.append(dict(id=f['id'],kind=kind,affected_cells=int((k>.2).sum())))
        # Coherent continental relief plus bounded local relief; no agent-count uplift.
        regional=np.clip(local_sums/np.maximum(1,local_weights/3),-.035,.04)
        self.h+=(np.clip(sums/np.maximum(1,weights),-.035,.05)+regional)*np.clip(np.abs(self.signed)/.035,0,1)
        for f,idx,d,t,k in coastal:
            a=f['height'];kind=f['kind'];w=f['width']
            if kind in ['island','peninsula']:
                eligible=np.ones(len(idx),bool) if kind=='peninsula' else self.signed[idx]<-.01
                target=1+a*(2*k-1)
                self.h[idx[eligible]]=np.maximum(self.h[idx[eligible]],target[eligible])
            elif kind=='bay':
                edge=np.abs(self.signed[idx])<.18
                self.h[idx[edge]]=np.minimum(self.h[idx[edge]],1+a*(1-2*k[edge]))
            elif kind=='lake':
                eligible=(self.signed[idx]>.05)&(k>.35)
                if eligible.any():
                    level=float(np.quantile(self.h[idx[eligible]],.25))-.003
                    basin=idx[eligible];self.h[basin]=np.minimum(self.h[basin],level-.006*k[eligible]);self.water[basin]=np.maximum(self.water[basin],level)
            elif kind=='beach':
                edge=(np.abs(self.h[idx]-1)<.012)&(k>.1)
                self.mat[idx[edge]]=self.names.index('shore')
            if kind!='beach':self.mat[idx[k>.65]]=self.names.index(f['biome'])
            self.audit.append(dict(id=f['id'],kind=kind,affected_cells=int((k>.2).sum())))
        self.h=np.clip(self.h,.9,1.13)
        self.make_rivers(rivers)
        land=self.h>=1
        self.mat[(self.h<1)]=self.names.index('ocean')
        self.mat[(self.h<1)&(self.h>.985)]=self.names.index('shallow_ocean')
        self.mat[land&(self.h<1.004)]=self.names.index('shore')
        self.mat[land&((np.abs(self.p[:,1])>.92)|(self.h>1.115))]=self.names.index('snow')
        self.mat[(self.water>1.001)&(self.h<self.water)]=self.names.index('lake')
        if hasattr(self,'river_mask'):self.mat[self.river_mask]=self.names.index('river')
        # High frequency geometric micro-relief only where the authored tool calls for it.
        self.surface=np.maximum(self.h,self.water)
        return self
    def make_rivers(self,features):
        if not features:return
        # Priority flood supplies an acyclic drainage tree whose roots are real oceans.
        h=np.maximum(self.h,self.water);parent=np.full(len(h),-1,np.int32);seen=self.h<1
        queue=[(float(h[i]),int(i)) for i in np.flatnonzero(seen)]
        heapq.heapify(queue);filled=h.copy();cols=self.nlon;rows=self.nlat
        while queue:
            level,i=heapq.heappop(queue);row,col=divmod(i,cols)
            for j in [(row-1)*cols+col if row else -1,(row+1)*cols+col if row+1<rows else -1,row*cols+(col-1)%cols,row*cols+(col+1)%cols]:
                if j<0 or seen[j]:continue
                seen[j]=True;parent[j]=i;filled[j]=max(float(h[j]),level+1e-7);heapq.heappush(queue,(float(filled[j]),j))
        self.river_mask=np.zeros(len(h),bool)
        paths=[];counts=Counter()
        expanded=[]
        for f in features:
            for branch,source in enumerate(f['path'][:3]):expanded.append({**f,'parent_id':f['id'],'id':f['id']+f'/branch-{branch}','path':[source]})
        for f in expanded:
            source=self.cell(np.array([f['path'][0]]))[0]
            # The source is chosen by the agent; invalid ocean sources are measured, not relocated.
            if self.h[source]<=1.005:
                self.audit.append(dict(id=f['id'],kind='river',affected_cells=0,error='source is not inland'));continue
            route=[];i=int(source)
            while i>=0 and self.h[i]>=1 and len(route)<len(h):route.append(i);i=int(parent[i])
            if i>=0:route.append(i)
            if len(route)<4:continue
            paths.append((f,route));counts.update(route)
        # Shared tree nodes use one common water level, so branches join without steps uphill.
        levels={}
        for f,route in paths:
            level=float(self.h[route[0]])-.002
            for j in route:
                level=min(level,float(self.h[j])-.001,levels.get(j,2.))
                level=max(1.,level);levels[j]=level
        # Propagate any lower confluence levels downstream; route order does not change grade.
        for _ in range(3):
            for _,route in paths:
                level=2.
                for j in route:level=min(level,levels[j]);levels[j]=level
        for f,route in paths:
            for j in route:
                row,col=divmod(j,cols);width=max(1,min(3,int(f['width']*cols/(2*math.pi))))
                for di in range(-width,width+1):
                    for dj in range(-width,width+1):
                        if di*di+dj*dj>width*width or not 0<=row+di<rows:continue
                        k=(row+di)*cols+(col+dj)%cols;level=levels[j]
                        self.h[k]=min(self.h[k],level-.004)
                        if level>1.0001:self.water[k]=max(self.water[k],level);self.river_mask[k]=True
            downs=all(levels[a]>=levels[b]-1e-7 for a,b in zip(route,route[1:]))
            self.river_routes.append(dict(parent_id=f.get('parent_id',f['id']),id=f['id'],name=f['name'],cells=len(route),reaches_ocean=bool(self.h[route[-1]]<1),downhill=downs,shared_cells=sum(counts[i]>1 for i in route),path=[self.p[i].tolist() for i in route[::max(1,len(route)//80)]],mouth=self.p[route[-1]].tolist()))
            self.audit.append(dict(id=f.get('parent_id',f['id']),kind='river',affected_cells=len(route)))
        # Exact shared centerline levels take precedence over overlapping bank widths.
        for j,level in levels.items():
            self.water[j]=level;self.h[j]=min(self.h[j],level-.004)
        self.deltas=0
        for _,route in paths:
            if len(route)<12:continue
            mouth=self.p[route[-1]];up=self.p[route[max(0,len(route)-5)]]
            outward=mouth-up;outward-=float(outward@mouth)*mouth
            outward/=max(np.linalg.norm(outward),1e-9);side=np.cross(mouth,outward)
            ids=np.flatnonzero(self.p@mouth>math.cos(.035));local=self.p[ids]-mouth
            u=local@outward;v=local@side
            fan=(u>0)&(u<.026)&(np.abs(v)<.006+u*.6)&(self.h[ids]<1.002)
            deposit=ids[fan];self.h[deposit]=np.maximum(self.h[deposit],1.003*(1-u[fan]*.02))
            # Three distributary channels fan out from the same river mouth.
            for branch in [-.45,0,.45]:
                channel=fan&(np.abs(v-branch*u)<.0025)
                self.h[ids[channel]]=.997;self.water[ids[channel]]=1
            if len(deposit)>3:self.deltas+=1
    def cell(self,p):
        lon=np.arctan2(p[:,0],p[:,2]);lat=np.arcsin(np.clip(p[:,1],-1,1))
        x=np.floor((lon+math.pi)/(2*math.pi)*self.nlon).astype(int)%self.nlon
        y=np.clip(np.floor((lat+math.pi/2)/math.pi*self.nlat).astype(int),0,self.nlat-1)
        return y*self.nlon+x
    def sample(self,p):
        # Bilinear radii avoid jagged atlas-grid edges; categorical material stays nearest.
        lon=np.arctan2(p[:,0],p[:,2]);lat=np.arcsin(np.clip(p[:,1],-1,1))
        x=(lon+math.pi)/(2*math.pi)*self.nlon-.5;y=np.clip((lat+math.pi/2)/math.pi*self.nlat-.5,0,self.nlat-1)
        x0=np.floor(x).astype(int);y0=np.floor(y).astype(int);tx=x-x0;ty=y-y0
        ids=[y0*self.nlon+x0%self.nlon,y0*self.nlon+(x0+1)%self.nlon,np.minimum(y0+1,self.nlat-1)*self.nlon+x0%self.nlon,np.minimum(y0+1,self.nlat-1)*self.nlon+(x0+1)%self.nlon]
        surface=getattr(self,'surface',None)
        if surface is None:surface=np.maximum(self.h,self.water)
        height=(surface[ids[0]]*(1-tx)+surface[ids[1]]*tx)*(1-ty)+(surface[ids[2]]*(1-tx)+surface[ids[3]]*tx)*ty
        return height,self.mat[self.cell(p)]
    def metrics(self):
        # Downsample to a fixed geographic grid for topology, leaving full atlas detail counts.
        p,area,shape=sample_grid(180,360);idx=self.cell(p);land=self.h[idx]>=1.;water=self.water[idx]>self.h[idx]+1e-5
        ocean=~land;seen=np.zeros(shape,bool);grid=land.reshape(shape);components=[]
        for a,b in zip(*np.where(grid)):
            if seen[a,b]:continue
            todo=deque([(a,b)]);seen[a,b]=True;weight=0
            while todo:
                i,j=todo.popleft();weight+=area[i*shape[1]+j]
                for ni,nj in [(i-1,j),(i+1,j),(i,(j-1)%shape[1]),(i,(j+1)%shape[1])]:
                    if 0<=ni<shape[0] and grid[ni,nj] and not seen[ni,nj]:seen[ni,nj]=True;todo.append((ni,nj))
            components.append(float(weight/area.sum()))
        major=sum(x>.015 for x in components);fraction=float(area[ocean].sum()/area.sum())
        mat=self.mat[idx];nonpolar=np.abs(p[:,1])<.8;snow=float(area[(mat==self.names.index('snow'))&nonpolar].sum()/area[nonpolar].sum())
        active=Counter(kind for _,kind in {(f['id'],f['kind']) for f in self.audit if f['affected_cells']>=3})
        routes=self.river_routes
        checks=dict(ocean_coverage=.60<=fraction<=.70,three_major_landmasses=major==3,nonpolar_snow=snow<=.05,
            terrain_kind_diversity=len(active)>=10,authored_detail=len(self.features)>=1400,
            draining_rivers=sum(r['reaches_ocean'] and r['downhill'] for r in routes)>=12)
        return dict(ocean_fraction=fraction,major_landmasses=major,islands=sum(.00001<x<=.015 for x in components),
            nonpolar_snow_fraction=snow,landmass_area_fractions=sorted(components,reverse=True),checks=checks,passed=all(checks.values()),
            detail=dict(authored_features=len(self.features),active_features=sum(active.values()),feature_kinds=dict(active),
            rivers=len(routes),estuary_deltas=getattr(self,'deltas',0),rivers_reaching_ocean=sum(r['reaches_ocean'] for r in routes),downhill_rivers=sum(r['downhill'] for r in routes),
            joined_rivers=sum(r['shared_cells']>2 for r in routes),wet_surface_fraction=float(area[water].sum()/area.sum())),
            sampling='180x360 geographic grid; cosine-area weights; drainage measured on full atlas')


def voxel_surface(atlas,radius,nregions):
    """Three XY slices in memory; never allocate a full O(radius³) voxel grid."""
    bound=math.ceil(radius*1.14)+2;axis=np.arange(-bound,bound+1,dtype=np.float32)
    xx,yy=np.meshgrid(axis,axis,indexing='ij');shape=xx.shape;flatxy=np.stack([xx.ravel(),yy.ravel()],axis=1)
    def slab(z):
        p=np.column_stack([flatxy,np.full(len(flatxy),z,np.float32)]);d=np.linalg.norm(p,axis=1)
        occupied=d<radius*.9;mat=np.zeros(len(d),np.int16)
        shell=(d>=radius*.9)&(d<=radius*1.14)
        if shell.any():
            unitp=p[shell]/d[shell,None];h,m=atlas.sample(unitp);occupied[shell]=d[shell]<=h*radius;mat[shell]=m
        return occupied.reshape(shape),mat.reshape(shape)
    prev=np.zeros(shape,bool);cur,material=slab(-bound);blocks=[]
    for z in range(-bound,bound+1):
        nxt,nextmat=slab(z+1) if z<bound else (np.zeros(shape,bool),None)
        interior=cur&prev&nxt
        for ax in [0,1]:interior &= np.roll(cur,1,axis=ax)&np.roll(cur,-1,axis=ax)
        surface=cur&~interior;i,j=np.where(surface)
        if len(i):
            xyz=np.column_stack([axis[i],axis[j],np.full(len(i),z)]).astype(np.int16)
            absxyz=np.abs(xyz);dominant=absxyz.argmax(axis=1);rows=np.arange(len(xyz));maximum=absxyz[rows,dominant]
            face=dominant*2+(xyz[rows,dominant]<0)
            a=np.minimum(nregions-1,np.maximum(0,((xyz[rows,(dominant+1)%3]/maximum+1)*nregions/2).astype(int)))
            b=np.minimum(nregions-1,np.maximum(0,((xyz[rows,(dominant+2)%3]/maximum+1)*nregions/2).astype(int)))
            owner=face*nregions*nregions+b*nregions+a
            blocks.append(np.column_stack([xyz,material[i,j],owner]).astype(np.int16))
        prev,cur,material=cur,nxt,nextmat
    return np.concatenate(blocks)


def compile_detail(world,output,atlas=None,radius=None):
    started=time.monotonic();atlas=atlas or Atlas(world).build();r=radius or world['radius']
    voxels=voxel_surface(atlas,r,world['subdivisions']);lod=voxel_surface(atlas,64,world['subdivisions']) if r>100 else voxels
    metrics=copy.deepcopy(world.get('metrics',{}));metrics.update(voxels=len(voxels),features=len(atlas.features),biomes=len({f['biome'] for f in atlas.features}),
        geography=atlas.metrics(),geometry_sha256=hashlib.sha256(voxels.tobytes()).hexdigest(),compile_seconds=time.monotonic()-started,
        overview_voxels=len(lod),atlas_cells=len(atlas.h))
    artifact={**world,'radius':r,'metrics':metrics,'palette':list(PALETTE.values()),'materials':list(PALETTE),
              'voxels':voxels.tolist(),'lod':{'radius':64 if r>100 else r,'voxels':lod.tolist()},'river_routes':atlas.river_routes}
    atomic_json(output,artifact);return metrics
