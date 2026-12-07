import sys,unittest,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_geography import planned_world
from detail_world import *

class DetailTests(unittest.TestCase):
 def test_polyline_crosses_boundary_continuously(self):
  a=unit([-.2,0,1]);b=unit([.2,0,1]);p=np.array([unit([x,.01,1]) for x in [-.001,0,.001]])
  distance,_=distance_to_path(p,[a,b]);self.assertLess(float(np.ptp(distance)),.00001)
 def test_scope_and_kind_diversity_validation(self):
  job=dict(id='test',region=0,level='regional',allowed_kinds=KINDS,frame=frame([0,0,1],.2))
  data={'features':[dict(name='f'+str(i),kind=k,points=[[-.5,0],[.5,0]],width=.015,height=.01,biome='forest',connects_to='') for i,k in enumerate(['ridge','valley','cliff','mesa']*2)]}
  self.assertEqual(len(validate_features(job,data,set())),8)
  data['features'][0]['points']=[[3,0]]
  with self.assertRaises(ValueError):validate_features(job,data,set())
 def test_rivers_drain_and_surface_compiler_is_unique(self):
  w=planned_world();w['radius']=24;c=w['geography']['continents'][0]['center']
  w['regions'][0]['features']=[dict(id='river-0',name='Test river',kind='river',path=[c,point(frame(c,.1),[.4,.2])],center=c,width=.012,height=.01,biome='forest',job='test',region=0,level='regional',connects_to='')]
  atlas=Atlas(w,64).build();self.assertGreaterEqual(len(atlas.river_routes),1)
  self.assertTrue(all(r['reaches_ocean'] and r['downhill'] for r in atlas.river_routes))
  v=voxel_surface(atlas,24,1);self.assertEqual(len(v),len({tuple(x[:3]) for x in v}))
  self.assertGreater(len(v),5000);self.assertTrue(np.all((v[:,3]>=0)&(v[:,3]<len(PALETTE))))
  self.assertTrue(np.all((v[:,4]>=0)&(v[:,4]<6)))

 def test_local_crater_survives_voxel_quantization(self):
  w=planned_world();w['radius']=205
  base=Atlas(w,128).build();center=base.p[base.cell(np.array([w['geography']['continents'][0]['center']]))[0]].tolist()
  f=dict(id='crater',name='Small crater',kind='crater',path=[center],center=center,width=.025,height=.006,biome='forest',job='test',region=0,level='regional',connects_to='')
  w['regions'][0]['features']=[f];sculpted=Atlas(w,128).build();i=sculpted.cell(np.array([center]))[0]
  self.assertGreater(float((base.h[i]-sculpted.h[i])*205),1.)

if __name__=='__main__':unittest.main()
