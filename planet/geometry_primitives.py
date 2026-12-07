"""Optional general signed-density arithmetic. No planet/terrain/material recipes."""
import numpy as np

def sphere(p,radius=1.0,center=(0.,0.,0.)):
    return radius-np.linalg.norm(p-np.asarray(center),axis=-1)

def box(p,half_extents,center=(0.,0.,0.)):
    q=np.abs(p-np.asarray(center))-np.asarray(half_extents)
    return -(np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(np.max(q,axis=-1),0))

def capsule(p,a,b,radius):
    a=np.asarray(a);b=np.asarray(b);v=b-a;t=np.clip(((p-a)@v)/max(float(v@v),1e-12),0,1)
    return radius-np.linalg.norm(p-a-t[...,None]*v,axis=-1)

def union(a,b):return np.maximum(a,b)
def intersection(a,b):return np.minimum(a,b)
def subtract(a,b):return np.minimum(a,-b)
