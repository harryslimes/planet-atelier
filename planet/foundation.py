"""PlanetBench foundation v1: geometry maths only; no world or biome recipes."""
import numpy as np

def direction(p):
    p=np.asarray(p);r=np.linalg.norm(p,axis=-1,keepdims=True)
    return np.divide(p,r,out=np.zeros_like(p,dtype=float),where=r>0)

def latlon(p):
    n=direction(p)
    return np.arcsin(np.clip(n[...,1],-1,1)),np.arctan2(n[...,2],n[...,0])

def angular_distance(p,latitude,longitude):
    """All angles in radians; y is north, longitude zero points along +x."""
    center=np.array([np.cos(latitude)*np.cos(longitude),np.sin(latitude),np.cos(latitude)*np.sin(longitude)])
    return np.arccos(np.clip(direction(p)@center,-1,1))

def sphere(p,radius=1.0,center=(0.,0.,0.)):
    return radius-np.linalg.norm(np.asarray(p)-np.asarray(center),axis=-1)

def box(p,half_extents,center=(0.,0.,0.)):
    q=np.abs(np.asarray(p)-np.asarray(center))-np.asarray(half_extents)
    return -(np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(np.max(q,axis=-1),0))

def capsule(p,a,b,radius):
    a=np.asarray(a);b=np.asarray(b);v=b-a;t=np.clip(((np.asarray(p)-a)@v)/max(float(v@v),1e-12),0,1)
    return radius-np.linalg.norm(np.asarray(p)-a-t[...,None]*v,axis=-1)

def union(a,b):return np.maximum(a,b)
def intersection(a,b):return np.minimum(a,b)
def subtract(a,b):return np.minimum(a,-b)

def material_id(ctx,name):return ctx['materials'][name]

def noise(p,seed=0):
    """Continuous seeded value noise in [-1,1], independent of sampling chunks."""
    p=np.asarray(p,dtype=float);cell=np.floor(p).astype(np.int64);f=p-cell;u=f*f*(3-2*f);out=np.zeros(p.shape[:-1])
    for x in (0,1):
        for y in (0,1):
            for z in (0,1):
                q=cell+np.array([x,y,z])
                h=np.sin(q[...,0]*127.1+q[...,1]*311.7+q[...,2]*74.7+int(seed)*19.19)*43758.5453
                value=2*(h-np.floor(h))-1
                weight=(u[...,0] if x else 1-u[...,0])*(u[...,1] if y else 1-u[...,1])*(u[...,2] if z else 1-u[...,2])
                out+=value*weight
    return out

# ---- Foundation v1.1: general noise and sphere tools (building blocks, not planet recipes) ----

def from_latlon(latitude,longitude):
    """Unit vectors for latitude/longitude in radians; inverse of latlon(). y is north, longitude 0 along +x toward +z."""
    lat=np.asarray(latitude,dtype=float);lon=np.asarray(longitude,dtype=float)
    return np.stack([np.cos(lat)*np.cos(lon),np.sin(lat),np.cos(lat)*np.sin(lon)],axis=-1)

def _hash(ix,iy,iz,seed):
    """Deterministic 32-bit integer hash of lattice cells (wrapping arithmetic)."""
    with np.errstate(over='ignore'):
        h=(ix.astype(np.uint32)*np.uint32(73856093))^(iy.astype(np.uint32)*np.uint32(19349663))^(iz.astype(np.uint32)*np.uint32(83492791))^np.uint32((int(seed)*2654435761)&0xffffffff)
        h^=h>>np.uint32(13);h*=np.uint32(0x5bd1e995);h^=h>>np.uint32(15)
    return h

_GRAD=np.array([[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1]],float)

def perlin(p,frequency=1.0,seed=0):
    """3D gradient (Perlin) noise in [-1,1]. Sample it at points on or near the sphere for seamless planet-wide patterns."""
    p=np.asarray(p,dtype=float)*frequency;cell=np.floor(p);f=p-cell;c=cell.astype(np.int64);u=f*f*f*(f*(f*6-15)+10);out=np.zeros(p.shape[:-1])
    for x in (0,1):
        for y in (0,1):
            for z in (0,1):
                g=_GRAD[_hash(c[...,0]+x,c[...,1]+y,c[...,2]+z,seed)%np.uint32(12)]
                d=f-np.array([x,y,z],float)
                w=(u[...,0] if x else 1-u[...,0])*(u[...,1] if y else 1-u[...,1])*(u[...,2] if z else 1-u[...,2])
                out+=w*(g*d).sum(-1)
    return np.clip(out,-1,1)

def fbm(p,octaves=5,frequency=1.0,lacunarity=2.0,gain=0.5,seed=0):
    """Fractal Brownian motion: summed octaves of perlin(), normalised to [-1,1]. More octaves add finer detail."""
    total=0.;norm=0.;amp=1.;freq=frequency
    for i in range(int(octaves)):total=total+amp*perlin(p,freq,seed+i);norm+=amp;amp*=gain;freq*=lacunarity
    return total/max(norm,1e-12)

def ridged(p,octaves=5,frequency=1.0,lacunarity=2.0,gain=0.5,seed=0):
    """Ridged multifractal in [0,1]: sharp crests where noise crosses zero (mountain chains, ridges)."""
    total=0.;norm=0.;amp=1.;freq=frequency
    for i in range(int(octaves)):total=total+amp*(1-np.abs(perlin(p,freq,seed+i)))**2;norm+=amp;amp*=gain;freq*=lacunarity
    return total/max(norm,1e-12)

def warp(p,amount=0.3,frequency=1.0,octaves=3,seed=0):
    """Domain warp: points displaced by smooth noise, shape (N,3). Feed the result into other noise for organic shapes."""
    p=np.asarray(p,dtype=float)
    return p+amount*np.stack([fbm(p,octaves,frequency,seed=seed+101),fbm(p,octaves,frequency,seed=seed+202),fbm(p,octaves,frequency,seed=seed+303)],axis=-1)

def worley(p,frequency=1.0,seed=0):
    """Cellular (Worley) noise: (f1, f2, cell_id). f1/f2 = distances to the nearest/second-nearest jittered feature points
    in lattice units; f2-f1 is small along cell borders (plate boundaries); cell_id is a stable integer per cell."""
    p=np.asarray(p,dtype=float)*frequency;cell=np.floor(p).astype(np.int64);n=p.shape[:-1]
    f1=np.full(n,np.inf);f2=np.full(n,np.inf);ident=np.zeros(n,np.int64)
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for dz in (-1,0,1):
                q=cell+np.array([dx,dy,dz]);h=_hash(q[...,0],q[...,1],q[...,2],seed)
                jitter=np.stack([(h&np.uint32(1023))/1023.,((h>>np.uint32(10))&np.uint32(1023))/1023.,((h>>np.uint32(20))&np.uint32(1023))/1023.],axis=-1)
                d=np.linalg.norm(q+jitter-p,axis=-1)
                closer=d<f1;f2=np.where(closer,f1,np.minimum(f2,d));ident=np.where(closer,h.astype(np.int64),ident);f1=np.where(closer,d,f1)
    return f1,f2,ident
