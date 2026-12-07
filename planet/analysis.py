#!/usr/bin/env python3
"""Scale-free structure and complexity measures for compiled voxel planets.

Every planet is first resampled onto the same angular grid (the "comparison grid"),
so no measure sees voxel counts: a 1M-voxel planet and a 50k-voxel planet are both
reduced to the same number of equal-footing cells before anything is computed.
Elevation is expressed in planet radii and, for shape measures, standardised to zero
mean and unit variance, so relief amplitude does not dominate either. Materials are
merged into visually distinct colour classes, so a palette split into ten shades of
lava does not read as ten times more varied than one lava material.

Measures are descriptive, not quality scores. See METRICS for what each one means.
"""
import argparse,json,lzma,math,re,sys
from pathlib import Path
import numpy as np

ANALYSIS_VERSION=1
GRIDS=(48,96,192)          # comparison grid rows; columns are twice this
DEFAULT_GRID=96
OCEAN=re.compile(r'ocean|sea\b|^sea|water|abyss|deep|reef|lagoon')
MI_DISTANCES=[3,5,7.5,10,15,20,30,45,60,90,120,150,180]
EC_LEVELS=np.linspace(-2.5,2.5,21)

# group: context | large-scale | complexity | earth
METRICS=[
 dict(key='radius',group='context',label='Radius (voxels)',fmt='int',help='Voxel radius of the export. Context only; no measure uses it directly.'),
 dict(key='voxels',group='context',label='Surface voxels',fmt='int',help='Exported surface voxel count. Context only: every measure is computed on the shared comparison grid, so this never enters a metric.'),
 dict(key='resolved',group='context',label='Resolves grid',fmt='bool',help='Whether each comparison-grid cell spans at least two voxels. If not, voxel staircases add false fine-scale roughness; choose a coarser grid.'),
 dict(key='relief_pct',group='context',label='Relief σ (% radius)',fmt='2',help='Area-weighted standard deviation of surface elevation, as a percentage of the planet radius. All shape measures below are standardised, so this does not feed into them.'),
 dict(key='spectral_slope',group='large-scale',label='Spectral slope β',fmt='2',help='Fit of per-mode elevation power C_ℓ ∝ ℓ^−β. High β (≳3): smooth, dominated by broad features. Low β (≲1): rough, noise-like. Earth\'s topography is roughly β≈2.'),
 dict(key='large_scale_share',group='large-scale',label='Large-scale power (ℓ≤6)',fmt='pct',help='Share of elevation variance in the broadest spherical harmonics (features wider than ~30°): continents and ocean basins.'),
 dict(key='correlation_length',group='large-scale',label='Correlation length',fmt='deg',help='Angular distance at which elevation correlation falls to 1/e. Larger means elevation is coherent over larger distances.'),
 dict(key='mi_long',group='large-scale',label='Long-range order',fmt='3',help='Mean mutual information between surface colour classes 30°–150° apart, as a fraction of colour entropy. Zero means distant points are independent; higher means global arrangement (banding, hemispheres, repeated structure).'),
 dict(key='zonality',group='large-scale',label='Zonality',fmt='3',help='Mutual information between colour class and latitude band, as a fraction of colour entropy. High for climate-banded planets (ice caps, desert belts).'),
 dict(key='scale_entropy',group='complexity',label='Scale richness',fmt='3',help='Normalised entropy of elevation variance across dyadic scales, from grid cells up to hemispheres. 1: equal structure at every scale. Near 0: all at one scale, either a single smooth blob or pure fine noise.'),
 dict(key='nongaussianity',group='complexity',label='Structure beyond noise',fmt='3',help='Distance between the elevation field\'s Euler-characteristic curve and that of random fields with the same power spectrum. Zero means the terrain is topologically indistinguishable from filtered noise; higher means organised forms such as plateaus, ridges and basins.'),
 dict(key='peaks',group='complexity',label='Prominent peaks',fmt='int',help='Local elevation maxima with topographic prominence above 0.5σ, measured on the band-limited field. Counts distinct uplands regardless of voxel count.'),
 dict(key='basins',group='complexity',label='Prominent basins',fmt='int',help='Local elevation minima with depth above 0.5σ (persistent homology of sublevel sets).'),
 dict(key='intricacy',group='complexity',label='Colour intricacy',fmt='2',help='Total length of boundaries between visually distinct colour classes, in great circles. Higher means more fragmented surface patterning. Noise also scores high here, so read it alongside local coherence.'),
 dict(key='mi_short',group='complexity',label='Local coherence',fmt='3',help='Mutual information between colour classes 5° apart, as a fraction of colour entropy. Organised patches score high; salt-and-pepper noise scores near zero.'),
 dict(key='randomness',group='complexity',label='Colour randomness',fmt='3',help='Compressed size of the colour map between a constant map (0) and the same colours shuffled randomly (1). Interesting structure usually sits mid-range.'),
 dict(key='color_classes',group='complexity',label='Colour classes',fmt='int',help='Visually distinct colour classes after merging palette entries within ΔE 10. Raw material count in brackets.'),
 dict(key='land_fraction',group='earth',label='Land fraction',fmt='pct',help='Area not covered by ocean-like materials (names containing ocean, sea, water, deep and similar). Earth: 29%.'),
 dict(key='bimodality',group='earth',label='Hypsometric bimodality',fmt='3',help='Sarle\'s bimodality coefficient of elevation. Values above 0.555 suggest two elevation populations, like Earth\'s continents and ocean floors.'),
 dict(key='coast_dimension',group='earth',label='Coastline dimension',fmt='2',help='Box-counting fractal dimension of the coastline within ±60° latitude. 1 means smooth; about 1.2–1.3 means Earth-like ruggedness. Blank if there is too little coast.'),
 dict(key='coupling',group='earth',label='Elevation–colour coupling',fmt='3',help='Mutual information between colour class and land elevation decile, as a fraction of colour entropy. High when surface type follows altitude, such as snow on peaks.'),
]


def load_planet(path):
 d=json.loads(Path(path).read_text())
 vox=np.asarray(d.get('voxels') or [],dtype=np.int32)
 if vox.ndim!=2 or len(vox)==0:raise ValueError('planet has no voxels')
 mats=[m if isinstance(m,str) else m.get('name','?') for m in d.get('materials') or []]
 pal=np.asarray(d.get('palette') or [[128,128,128]]*max(len(mats),1),dtype=float)
 return dict(title=d.get('title') or Path(path).parent.name,status=d.get('status'),radius=int(d.get('radius') or 0),voxels=vox,materials=mats,palette=pal)


def _lab(rgb):
 c=np.asarray(rgb,float)/255;c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92)
 xyz=c@np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]).T/np.array([.9505,1,1.089])
 f=np.where(xyz>.008856,np.cbrt(xyz),7.787*xyz+16/116)
 return np.column_stack([116*f[:,1]-16,500*(f[:,0]-f[:,1]),200*(f[:,1]-f[:,2])])


def colour_classes(palette,used,threshold=10.):
 """Union palette entries whose CIELAB distance is below threshold; only used entries count."""
 lab=_lab(palette);n=len(palette);parent=list(range(n))
 def find(a):
  while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
  return a
 idx=[i for i in range(n) if used[i]]
 for a in idx:
  for b in idx:
   if a<b and np.linalg.norm(lab[a]-lab[b])<threshold:parent[find(a)]=find(b)
 roots=sorted({find(i) for i in idx});remap={r:k for k,r in enumerate(roots)}
 return np.array([remap.get(find(i),0) for i in range(n)]),len(roots)


def grid_geometry(nlat):
 """Gauss-Legendre latitude bands (exact spherical-harmonic quadrature), equal longitude columns."""
 x,w=np.polynomial.legendre.leggauss(nlat)
 edges=np.concatenate([[-1],-1+np.cumsum(w)]);edges[-1]=1
 return dict(nlat=nlat,ncol=2*nlat,x=x,w=w,edges=edges,lat=np.arcsin(x),area=np.repeat(w[:,None]/(2*nlat),2*nlat,axis=1)/2)


def _neighbour_fill(value,have):
 """Fill empty cells from the mean of filled neighbours, repeatedly (longitude wraps)."""
 value=value.copy();have=have.copy()
 for _ in range(4*value.shape[0]):
  if have.all():break
  s=np.zeros_like(value);c=np.zeros(value.shape[:2])
  for di,dj in ((0,1),(0,-1),(1,0),(-1,0)):
   hv=np.roll(have,dj,axis=1);vv=np.roll(value,dj,axis=1)
   if di:
    hv=np.roll(hv,di,axis=0);vv=np.roll(vv,di,axis=0)
    edge=0 if di>0 else -1;hv[edge]=False
   s+=vv*(hv[...,None] if value.ndim==3 else hv);c+=hv
  new=(~have)&(c>0)
  value[new]=(s[new]/(c[new][:,None] if value.ndim==3 else c[new]))
  have|=new
 return value


def min_radius(nlat):
 """Smallest voxel radius giving two voxels per comparison cell; below it, voxel staircases read as fine-scale roughness."""
 return 2*nlat/math.pi*.999


def best_grid(radii):
 """Finest comparison grid that every planet resolves (coarsest grid if none does)."""
 return max([n for n in GRIDS if all(r>=min_radius(n) for r in radii)] or [GRIDS[0]])


def resample(planet,nlat=DEFAULT_GRID):
 """Outermost surface per voxel-sized cell, then area-averaged into the comparison grid."""
 vox=planet['voxels'];R=planet['radius'] or float(np.linalg.norm(vox[:,:3],axis=1).max())
 g=grid_geometry(nlat);p=vox[:,:3].astype(float);r=np.linalg.norm(p,axis=1);r[r==0]=1
 lat=np.arcsin(np.clip(p[:,1]/r,-1,1));lon=np.arctan2(p[:,0],p[:,2])
 nf=max(nlat,int(math.ceil(math.pi*R)));mf=2*nf
 fi=np.minimum(((lat+math.pi/2)/math.pi*nf).astype(int),nf-1);fj=np.minimum(((lon+math.pi)/(2*math.pi)*mf).astype(int),mf-1)
 cell=fi*mf+fj;order=np.lexsort((r,cell));cs=cell[order];last=np.r_[cs[1:]!=cs[:-1],True]
 top=order[last];fc=cs[last];fr=r[top];fm=np.clip(vox[top,3],0,len(planet['palette'])-1)
 flat=(fc//mf+.5)/nf*math.pi-math.pi/2;flon=(fc%mf+.5)/mf*2*math.pi-math.pi
 wt=np.cos(flat)
 row=np.clip(np.searchsorted(g['edges'],np.sin(flat))-1,0,nlat-1);col=np.minimum(((flon+math.pi)/(2*math.pi)*g['ncol']).astype(int),g['ncol']-1)
 ac=row*g['ncol']+col;ncell=nlat*g['ncol']
 used=np.bincount(fm,minlength=len(planet['palette']))>0
 cls,K=colour_classes(planet['palette'],used)
 wsum=np.bincount(ac,wt,ncell);have=wsum>0
 h=np.bincount(ac,wt*(fr/R-1),ncell)/np.where(have,wsum,1)
 soft=np.bincount(ac*K+cls[fm],wt,ncell*K).reshape(ncell,K)/np.where(have,wsum,1)[:,None]
 oc=np.array([bool(OCEAN.search(m.lower())) for m in planet['materials']]+[False]*(len(planet['palette'])-len(planet['materials'])),bool)[:len(planet['palette'])]
 ocean=np.bincount(ac,wt*oc[fm],ncell)/np.where(have,wsum,1)
 # Materials' display colour per class: area-weighted mean palette colour.
 cw=np.bincount(cls[fm],wt,K);ccol=np.stack([np.bincount(cls[fm],wt*planet['palette'][fm,c],K) for c in range(3)],1)/np.maximum(cw,1e-12)[:,None]
 sh=(nlat,g['ncol']);have=have.reshape(sh)
 coverage=float((have*g['area']).sum()/g['area'].sum())
 h=_neighbour_fill(h.reshape(sh),have);soft=_neighbour_fill(soft.reshape(*sh,K),have);ocean=_neighbour_fill(ocean.reshape(sh),have)
 return dict(g=g,h=h,soft=soft,cls=soft.argmax(2),K=K,class_colors=ccol,ocean=ocean>.5,coverage=coverage,
  resolved=bool(R>=min_radius(nlat)),radius=int(R),materials_used=int(used.sum()))


# ---- spherical harmonics (orthonormal, real fields) ----
_LEG={}
def legendre(L,x):
 key=(L,len(x),float(x[0]))
 if key in _LEG:return _LEG[key]
 P=np.zeros((L+1,L+1,len(x)));s=np.sqrt(1-x*x);P[0,0]=math.sqrt(1/(4*math.pi))
 for m in range(1,L+1):P[m,m]=-math.sqrt((2*m+1)/(2*m))*s*P[m-1,m-1]
 for m in range(L):P[m+1,m]=math.sqrt(2*m+3)*x*P[m,m]
 for m in range(L+1):
  for l in range(m+2,L+1):
   a=math.sqrt((4*l*l-1)/(l*l-m*m));b=math.sqrt(((l-1)**2-m*m)/(4*(l-1)**2-1));P[l,m]=a*(x*P[l-1,m]-b*P[l-2,m])
 _LEG[key]=P;return P


def sh_analyse(f,g,L):
 P=legendre(L,g['x']);F=np.fft.rfft(f,axis=1)[:,:L+1]*(2*math.pi/g['ncol'])
 return np.einsum('lmi,im->lm',P*g['w'],F)


def sh_synthesise(a,g):
 L=a.shape[0]-1;P=legendre(L,g['x']);G=np.einsum('lm,lmi->im',a,P)
 X=np.zeros((g['nlat'],g['ncol']//2+1),complex);X[:,:L+1]=G
 return np.fft.irfft(X,n=g['ncol'],axis=1)*g['ncol']


def power_per_degree(a):
 p=np.abs(a)**2;return p[:,0]+2*p[:,1:].sum(1)


def gaussian_surrogate(S,g,rng):
 L=len(S)-1;a=np.zeros((L+1,L+1),complex)
 for l in range(1,L+1):
  sd=math.sqrt(S[l]/(2*l+1));a[l,0]=rng.normal()*sd;a[l,1:l+1]=(rng.normal(size=l)+1j*rng.normal(size=l))*sd/math.sqrt(2)
 return sh_synthesise(a,g)


# ---- topology ----
def euler_characteristic(mask):
 """χ of the union of closed cells on the lat/long sphere complex (pole rows meet at pole vertices)."""
 n,m=mask.shape;F=int(mask.sum())
 if F==0:return 0
 # horizontal edges on the n-1 internal latitude circles, touching the cells above and below
 Eh=int((mask[:-1]|mask[1:]).sum())
 # meridian edges between column neighbours in each row
 Em=int((mask|np.roll(mask,1,axis=1)).sum())
 up=mask[:-1]|mask[1:];Vc=int((up|np.roll(up,1,axis=1)).sum())
 V=Vc+int(mask[0].any())+int(mask[-1].any())
 return V-(Eh+Em)+F


def ec_curve(z):return np.array([euler_characteristic(z>=v) for v in EC_LEVELS])


def persistence_counts(z,threshold):
 """Number of 0-dimensional superlevel features of z with persistence above threshold."""
 n,m=z.shape;flat=z.ravel();order=np.argsort(-flat,kind='stable');parent=-np.ones(n*m,dtype=np.int64);peak=np.zeros(n*m)
 def find(a):
  root=a
  while parent[root]!=root:root=parent[root]
  while parent[a]!=root:parent[a],a=root,parent[a]
  return root
 count=0
 for c in order:
  i,j=divmod(int(c),m);parent[c]=c;peak[c]=flat[c]
  nb=[i*m+(j+1)%m,i*m+(j-1)%m]
  if i>0:nb.append((i-1)*m+j)
  else:nb.append(i*m+(j+m//2)%m)
  if i<n-1:nb.append((i+1)*m+j)
  else:nb.append(i*m+(j+m//2)%m)
  for q in nb:
   if parent[q]<0:continue
   a,b=find(c),find(q)
   if a==b:continue
   if peak[a]<peak[b]:a,b=b,a
   if peak[b]-flat[c]>threshold:count+=1
   parent[b]=a
 return count


# ---- information measures ----
def _entropy(p):
 p=p[p>0];return float(-(p*np.log2(p)).sum())


def mutual_information(joint):
 joint=joint/joint.sum();return _entropy(joint.sum(1))+_entropy(joint.sum(0))-_entropy(joint.ravel())


def _lookup(g,v):
 row=np.clip(np.searchsorted(g['edges'],v[:,1])-1,0,g['nlat']-1)
 col=np.minimum(((np.arctan2(v[:,0],v[:,2])+math.pi)/(2*math.pi)*g['ncol']).astype(int),g['ncol']-1)
 return row,col


def mi_by_distance(cls,K,g,distances,samples=40000,seed=7):
 """Bias-corrected MI between colour classes at pairs of uniformly random points a fixed angle apart."""
 rng=np.random.default_rng(seed);out=[]
 H=None
 for d in distances:
  z=rng.uniform(-1,1,samples);ph=rng.uniform(0,2*math.pi,samples);s=np.sqrt(1-z*z)
  p=np.column_stack([s*np.sin(ph),z,s*np.cos(ph)])
  ref=np.where(np.abs(p[:,1:2])<.9,np.array([[0,1,0]]),np.array([[1,0,0]]))
  e1=np.cross(p,ref);e1/=np.linalg.norm(e1,axis=1)[:,None];e2=np.cross(p,e1)
  al=rng.uniform(0,2*math.pi,samples);t=math.radians(d)
  q=math.cos(t)*p+math.sin(t)*(np.cos(al)[:,None]*e1+np.sin(al)[:,None]*e2)
  a=cls[_lookup(g,p)];b=cls[_lookup(g,q)]
  joint=np.bincount(a*K+b,minlength=K*K).reshape(K,K).astype(float)
  pa=joint.sum(1);pb=joint.sum(0);ha=_entropy(pa/samples)
  mi=mutual_information(joint)-((joint>0).sum()-(pa>0).sum()-(pb>0).sum()+1)/(2*samples*math.log(2))
  H=ha if H is None else H
  out.append(max(mi,0)/ha if ha>1e-9 else 0.)
 return out


def compression_randomness(cls,seed=3):
 data=cls.astype(np.uint8).tobytes();c=lambda b:len(lzma.compress(b,preset=6))
 const=c(np.zeros_like(cls,np.uint8).tobytes());shuf=c(np.random.default_rng(seed).permutation(cls.ravel()).astype(np.uint8).tobytes())
 return float(np.clip((c(data)-const)/max(shuf-const,1),0,1.5))


def boundary_length(cls,g):
 """Total length (radians) of edges between cells of different class."""
 lat_edges=np.arcsin(g['edges']);dlon=2*math.pi/g['ncol']
 ew=(cls!=np.roll(cls,1,axis=1))*(lat_edges[1:]-lat_edges[:-1])[:,None]
 ns=(cls[:-1]!=cls[1:])*(np.cos(lat_edges[1:-1])*dlon)[:,None]
 return float(ew.sum()+ns.sum())


def box_dimension(mask,sizes):
 n,m=mask.shape;counts=[]
 for s in sizes:
  nn,mm=n//s,m//s
  if nn<2:break
  counts.append(mask[:nn*s,:mm*s].reshape(nn,s,mm,s).any((1,3)).sum())
 if len(counts)<3 or min(counts)==0:return None
 return float(-np.polyfit(np.log(sizes[:len(counts)]),np.log(counts),1)[0])


def dyadic_variance(z,g):
 """Share of (standardised) variance lost at each 2x2 coarse-graining step, finest first; last entry is the residual."""
 w=g['area'].copy();f=z.copy();shares=[];scales=[]
 while f.shape[0]%2==0 and f.shape[0]>=4:
  n,m=f.shape;W=w.reshape(n//2,2,m//2,2).sum((1,3));F=(f*w).reshape(n//2,2,m//2,2).sum((1,3))/W
  up=np.repeat(np.repeat(F,2,0),2,1);shares.append(float((w*(f-up)**2).sum()));scales.append(180/n)
  f,w=F,W
 mean=(f*w).sum()/w.sum();shares.append(float((w*(f-mean)**2).sum()));scales.append(180/f.shape[0])
 tot=sum(shares);return [s/tot for s in shares],scales


def analyse(planet,nlat=DEFAULT_GRID,surrogates=8):
 s=resample(planet,nlat);g=s['g'];A=g['area']/g['area'].sum();L=nlat//2
 h=s['h'];mu=float((A*h).sum());sd=float(np.sqrt((A*(h-mu)**2).sum()));z=(h-mu)/max(sd,1e-12)
 # Spectrum, correlation length, band-limited field for topology.
 a=sh_analyse(z,g,L);S=power_per_degree(a);S[0]=0;Sl=S[1:];tot=Sl.sum() or 1
 ell=np.arange(L+1);Cl=S/(2*ell+1)
 fit=ell>=2;beta=float(-np.polyfit(np.log(ell[fit]),np.log(np.maximum(Cl[fit],1e-30)),1)[0])
 theta=np.radians(np.linspace(0,180,721));corr=np.polynomial.legendre.legval(np.cos(theta),S)/tot
 below=np.where(corr<1/math.e)[0];xi=float(np.degrees(theta[below[0]])) if len(below) else 180.
 Lt=max(8,L//2);at=a.copy();at[Lt+1:]=0;zl=sh_synthesise(at,g);zl=(zl-(A*zl).sum())/np.sqrt((A*(zl-(A*zl).sum())**2).sum())
 ec=ec_curve(zl);rng=np.random.default_rng(11);sur=[]
 for _ in range(surrogates):
  y=gaussian_surrogate(np.where(ell<=Lt,S,0),g,rng);y=(y-(A*y).sum())/np.sqrt((A*(y-(A*y).sum())**2).sum());sur.append(ec_curve(y))
 sur=np.array(sur);ecs=sur.mean(0);ng=float(np.abs(ec-ecs).sum()/max(np.abs(ecs).sum(),1))
 shares,scales=dyadic_variance(z,g);se=float(-sum(p*math.log(p) for p in shares if p>0)/math.log(len(shares)))
 # Colour-class measures.
 cls=s['cls'];K=s['K'];pc=np.bincount(cls.ravel(),A.ravel(),K);H=_entropy(pc)
 dists=[d for d in MI_DISTANCES if d>=1.5*180/nlat]
 mi=mi_by_distance(cls,K,g,dists) if K>1 else [0.]*len(dists)
 def near(t):return mi[int(np.argmin([abs(d-t) for d in dists]))]
 longr=[m for d,m in zip(dists,mi) if 30<=d<=150]
 band=np.clip(((np.sin(g['lat'])+1)/2*12).astype(int),0,11)
 jz=np.zeros((12,K));np.add.at(jz,(np.repeat(band[:,None],g['ncol'],1).ravel(),cls.ravel()),A.ravel())
 land=~s['ocean'];lf=float(A[land].sum())
 coupling=None
 if lf>.02 and K>1 and H>1e-9:
  hl=h[land];dec=np.clip(np.searchsorted(np.quantile(hl,np.linspace(0,1,11)[1:-1]),hl),0,9)
  jc=np.zeros((10,K));np.add.at(jc,(dec,cls[land]),A[land]);coupling=mutual_information(jc)/max(_entropy(jc.sum(0)/jc.sum()),1e-9)
 sea=~land;edge=np.zeros((1,sea.shape[1]),bool)
 coast=land&(np.roll(sea,1,1)|np.roll(sea,-1,1)|np.vstack([sea[1:],edge])|np.vstack([edge,sea[:-1]]))
 band60=np.abs(np.degrees(g['lat']))<60;cm=coast[band60]
 cd=box_dimension(cm,[2,4,8,16]) if .03<lf<.97 and cm.sum()>=40 else None
 m3=(A*z**3).sum();m4=(A*z**4).sum()-3;bim=float((m3**2+1)/(m4+3))
 hq=np.quantile(h,[.01,.99]);hyp_x=np.linspace(0,1,41);hn=np.clip((h-hq[0])/max(hq[1]-hq[0],1e-12),0,1)
 hyp=[float(A[hn>=x].sum()) for x in hyp_x]
 randomness=compression_randomness(cls) if K>1 else 0.
 peaks=persistence_counts(zl,.5);basins=persistence_counts(-zl,.5)
 metrics=dict(radius=s['radius'],voxels=int(len(planet['voxels'])),resolved=s['resolved'],relief_pct=100*sd,
  spectral_slope=beta,large_scale_share=float(Sl[:6].sum()/tot),correlation_length=xi,
  mi_long=float(np.mean(longr)) if longr else None,zonality=float(mutual_information(jz)/H) if H>1e-9 else 0.,
  scale_entropy=se,nongaussianity=ng,peaks=peaks,basins=basins,intricacy=boundary_length(cls,g)/(2*math.pi),
  mi_short=float(near(5)),randomness=randomness,color_classes=K,materials_used=s['materials_used'],
  land_fraction=lf,bimodality=bim,coast_dimension=cd,coupling=float(coupling) if coupling is not None else None)
 r=lambda v,n=4:[round(float(x),n) for x in v]
 curves=dict(spectrum=dict(ell=list(range(1,L+1)),power=r(Sl/tot,6)),
  correlation=dict(deg=r(np.degrees(theta[::8]),1),value=r(corr[::8])),
  mi=dict(deg=dists,value=r(mi)),dyadic=dict(scale_deg=r(scales,2),share=r(shares)),
  euler=dict(level=r(EC_LEVELS,2),planet=[int(v) for v in ec],surrogate=r(ecs,2),surrogate_sd=r(sur.std(0),2)),
  hypsometry=dict(x=r(hyp_x,3),area=r(hyp)))
 maps=dict(nlat=nlat,ncol=g['ncol'],lat=r(np.degrees(g['lat']),3),classes=cls.astype(int).ravel().tolist(),
  class_colors=[[int(round(c)) for c in col] for col in s['class_colors']],
  elevation=r(zl.ravel(),3),coverage=round(s['coverage'],4))
 return dict(version=ANALYSIS_VERSION,grid=nlat,title=planet['title'],status=planet['status'],metrics=metrics,curves=curves,maps=maps)


def main():
 ap=argparse.ArgumentParser(description=__doc__.split('\n')[0]);ap.add_argument('planets',nargs='+');ap.add_argument('--grid',type=int,default=DEFAULT_GRID,choices=GRIDS);ap.add_argument('--json',action='store_true')
 args=ap.parse_args();rows=[]
 for p in args.planets:
  res=analyse(load_planet(p),args.grid)
  if args.json:print(json.dumps(res));continue
  rows.append((p,res['metrics']))
 if args.json:return
 keys=[m['key'] for m in METRICS]
 for p,m in rows:
  print(p);print('  '+'  '.join(f"{k}={m[k]:.3g}" if isinstance(m[k],float) else f"{k}={m[k]}" for k in keys))

if __name__=='__main__':main()
