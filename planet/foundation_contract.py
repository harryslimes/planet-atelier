"""Public conformance checks, executed inside the same sandbox as generated code.
These check mathematical compatibility, not world quality or malicious-code security.
"""
import numpy as np

SPEC='''PlanetBench foundation API v1. Implement foundation.py using Python/NumPy.
All functions are vectorized for p shape (N,3), including N=0 and the origin. Outputs must be finite. Coordinates and distances use planet radius 1.0; y is north. ALL angles are radians; longitude zero points along +x and increases toward +z.
direction(p) -> (N,3), unit vectors, zero at origin.
latlon(p) -> (latitude,longitude) each (N,), radians.
angular_distance(p,latitude,longitude) -> (N,), great-circle angle in radians to the supplied center direction. At origin any finite angle is acceptable.
sphere(p,radius=1.0,center=(0,0,0)), box(p,half_extents,center=(0,0,0)), capsule(p,a,b,radius) -> signed distances (N,), POSITIVE inside, NEGATIVE outside, zero on boundary. Degenerate capsule a==b is a sphere.
union(a,b)=maximum(a,b), intersection(a,b)=minimum(a,b), subtract(a,b)=minimum(a,-b). These combine signed distance fields; intersections/unions need not remain exact Euclidean distance everywhere.
noise(p,seed=0) -> (N,), continuous deterministic nonconstant values in [-1,1], seeded, invariant under chunking, ordering and repeat calls. No specific noise algorithm is required. Do not normalize by the min/max of the current batch.
material_id(ctx,name) -> ctx['materials'][name], preserve integer IDs; unknown name raises KeyError. The host owns append-only material registration.
v1.1 noise and sphere tools (all vectorized, deterministic, chunk-invariant; seeds select independent patterns):
from_latlon(latitude,longitude) -> (N,3) unit vectors, inverse of latlon.
perlin(p,frequency=1.0,seed=0) -> (N,) gradient noise in [-1,1]. Sample on the sphere (e.g. perlin(direction(p)*k)) for seamless planet-wide patterns.
fbm(p,octaves=5,frequency=1.0,lacunarity=2.0,gain=0.5,seed=0) -> (N,) fractal noise in [-1,1].
ridged(p,octaves=5,frequency=1.0,lacunarity=2.0,gain=0.5,seed=0) -> (N,) ridged fractal in [0,1] (sharp crests).
warp(p,amount=0.3,frequency=1.0,octaves=3,seed=0) -> (N,3) domain-warped points.
worley(p,frequency=1.0,seed=0) -> (f1,f2,cell_id): distances to nearest/second-nearest cell points (f1<=f2) and a stable integer id per cell.
Workers apply modules in sorted ID order to the incoming field. Shared foundation stays fixed during the worker phase; planet-specific helpers live in shared.py. Extensions may add functions while preserving this interface.
Base and worker fields must use the same signed-distance convention in radius units. Do NOT use binary occupancy values as distances. Carve with subtract/intersection; adding a distance offset moves a surface only where the field has that meaning.
'''

def validate(f):
    checks=[]
    def equal(name,actual,expected):
        a=np.asarray(actual);b=np.asarray(expected)
        if a.shape!=b.shape or not np.isfinite(a).all() or not np.allclose(a,b,atol=2e-5,rtol=2e-5):raise ValueError('Foundation contract: '+name)
        checks.append(name)
    p=np.array([[0.,0.,0.],[1.,0.,0.],[0.,2.,0.],[0.,0.,-3.],[.3,.4,0.]])
    equal('direction',f.direction(p),[[0,0,0],[1,0,0],[0,1,0],[0,0,-1],[.6,.8,0]])
    lat,lon=f.latlon(p[1:4]);equal('latitude radians',lat,[0,np.pi/2,0]);equal('longitude radians',np.asarray(lon)[[0,2]],[0,-np.pi/2])
    equal('angular distance radians',f.angular_distance(p[1:4],0.,0.),[0,np.pi/2,np.pi/2])
    equal('sphere distance units',f.sphere(p),1-np.linalg.norm(p,axis=1))
    equal('translated sphere',f.sphere(p,.3,(.1,.2,.3)),.3-np.linalg.norm(p-[.1,.2,.3],axis=1))
    equal('box distances',f.box(np.array([[0.,0.,0.],[2.,0.,0.],[2.,3.,0.]]),(1,2,3)),[1,-1,-np.sqrt(2)])
    equal('translated box',f.box(np.array([[4.,5.,6.],[6.,5.,6.]]),(1,2,3),(4,5,6)),[1,-1])
    equal('capsule',f.capsule(p,(0,0,0),(0,1,0),.2),[.2,-.8,-.8,-2.8,-.1])
    equal('degenerate capsule',f.capsule(p,(0,0,0),(0,0,0),.2),.2-np.linalg.norm(p,axis=1))
    a=np.array([-.3,.2,.4]);b=np.array([.1,-.5,.6])
    for name,expected in [('union',np.maximum(a,b)),('intersection',np.minimum(a,b)),('subtract',np.minimum(a,-b))]:equal(name,getattr(f,name)(a,b),expected)
    q=np.random.default_rng(351).uniform(-2,2,(37,3));v=np.asarray(f.noise(q,7))
    if v.shape!=(37,) or not np.isfinite(v).all() or np.max(np.abs(v))>1.00001 or np.ptp(v)<.001:raise ValueError('Foundation contract: bounded nonconstant noise')
    equal('noise chunk invariance',np.concatenate([f.noise(q[:13],7),f.noise(q[13:],7)]),v)
    equal('noise repeatability',f.noise(q,7),v);equal('noise order invariance',f.noise(q[::-1],7),v[::-1])
    if np.allclose(v,f.noise(q,8)):raise ValueError('Foundation contract: seed must affect noise')
    if np.max(np.abs(v-f.noise(q+1e-7,7)))>.01:raise ValueError('Foundation contract: noise discontinuity')
    for points in [np.empty((0,3)),np.zeros((1,3))]:
        for name,values,shape in [('direction',f.direction(points),(len(points),3)),('sphere',f.sphere(points),(len(points),)),('noise',f.noise(points,7),(len(points),)),('angle',f.angular_distance(points,0.,0.),(len(points),))]:
            values=np.asarray(values)
            if values.shape!=shape or not np.isfinite(values).all():raise ValueError('Foundation contract: empty/origin '+name)
    if f.material_id({'materials':{'custom':3}},'custom')!=3:raise ValueError('Foundation contract: stable material IDs')
    try:f.material_id({'materials':{}},'absent')
    except KeyError:pass
    else:raise ValueError('Foundation contract: unknown material must raise KeyError')
    checks.extend(['noise bounds, continuity and seed','empty batches and origin','material IDs'])
    # v1.1 tools
    lat=np.array([0.,np.pi/2,-.4,.3]);lon=np.array([0.,0.,1.2,-2.5]);u=np.asarray(f.from_latlon(lat,lon))
    equal('from_latlon unit vectors',np.linalg.norm(u,axis=1),np.ones(4));la,lo=f.latlon(u);equal('from_latlon inverts latlon',np.asarray(la),lat);equal('from_latlon longitude',np.asarray(lo)[[0,2,3]],lon[[0,2,3]])
    for name,fn,lo_,hi_ in [('perlin',lambda x:f.perlin(x,2.,5),-1,1),('fbm',lambda x:f.fbm(x,4,2.,seed=5),-1,1),('ridged',lambda x:f.ridged(x,4,2.,seed=5),0,1)]:
        v=np.asarray(fn(q))
        if v.shape!=(37,) or not np.isfinite(v).all() or v.min()<lo_-1e-9 or v.max()>hi_+1e-9 or np.ptp(v)<.001:raise ValueError('Foundation contract: bounded nonconstant '+name)
        equal(name+' chunk invariance',np.concatenate([fn(q[:13]),fn(q[13:])]),v);equal(name+' order invariance',fn(q[::-1]),v[::-1])
        if np.max(np.abs(v-fn(q+1e-7)))>.01:raise ValueError('Foundation contract: '+name+' discontinuity')
    if np.allclose(f.perlin(q,2.,5),f.perlin(q,2.,6)):raise ValueError('Foundation contract: seed must affect perlin')
    w=np.asarray(f.warp(q,.3,1.,seed=2))
    if w.shape!=(37,3) or not np.isfinite(w).all():raise ValueError('Foundation contract: warp shape')
    equal('warp chunk invariance',np.concatenate([f.warp(q[:13],.3,1.,seed=2),f.warp(q[13:],.3,1.,seed=2)]),w)
    f1,f2,cid=[np.asarray(x) for x in f.worley(q,2.,4)]
    if f1.shape!=(37,) or f2.shape!=(37,) or cid.shape!=(37,) or (f1>f2+1e-12).any() or not np.issubdtype(cid.dtype,np.integer):raise ValueError('Foundation contract: worley outputs')
    equal('worley chunk invariance',np.concatenate([f.worley(q[:13],2.,4)[0],f.worley(q[13:],2.,4)[0]]),f1)
    checks.extend(['v1.1 noise tools: bounds, invariance, continuity, seed'])
    return {'api':'planetbench-foundation-1.1','passed':True,'checks':checks,'scope':'Mathematical compatibility probes, not a proof of correctness or visual quality'}
