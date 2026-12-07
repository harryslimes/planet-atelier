import math,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from measure import measure,evaluate,validate_requirements

MATS=[dict(name='ocean',ocean=True),dict(name='land'),dict(name='lava')]

def shell(radius,centers,cap_degrees,bump=0):
 """Surface voxels of a sphere; land inside angular caps, optionally raised."""
 r=np.arange(-radius-3,radius+4);x,y,z=np.meshgrid(r,r,r,indexing='ij');p=np.column_stack([x.ravel(),y.ravel(),z.ravel()])
 n=np.linalg.norm(p,axis=1);d=p/np.maximum(n,1e-9)[:,None];land=np.zeros(len(p),bool)
 for lat,lon in centers:
  c=np.array([math.cos(math.radians(lat))*math.cos(math.radians(lon)),math.sin(math.radians(lat)),math.cos(math.radians(lat))*math.sin(math.radians(lon))])
  land|=np.degrees(np.arccos(np.clip(d@c,-1,1)))<cap_degrees
 surface=np.abs(n-(radius+bump*land))<.87
 return np.column_stack([p[surface],land[surface].astype(int)])

class MeasureTests(unittest.TestCase):
 def test_separate_and_merged_continents(self):
  apart=[(0,0),(0,90),(0,180),(0,-90)]
  self.assertEqual(measure(shell(30,apart,25),MATS,30)['landmasses']['major_count'],4)
  # The failed planner layout: 38 degree caps whose centres are only 60 degrees apart merge.
  merged=[(45,45),(-45,45),(0,-90),(0,90)]
  self.assertLess(measure(shell(30,merged,38),MATS,30)['landmasses']['major_count'],4)
 def test_fractions_relief_and_checks(self):
  m=measure(shell(30,[(0,0)],40,bump=2),MATS,30)
  self.assertAlmostEqual(m['ocean_fraction']+m['land_fraction'],1,places=5)
  self.assertGreater(m['relief']['land_p95'],m['material_elevation']['ocean'])
  reqs=validate_requirements([dict(requirement='one continent',metric='landmasses.major_count',op='==',value=1,stage='base'),dict(requirement='lava',metric='surface_fraction.lava',op='>=',value=.01),dict(requirement='mostly ocean',metric='ocean_fraction',op='between',value=[.6,.95])])
  results={r['requirement']:r['passed'] for r in evaluate(reqs,m)}
  self.assertEqual(results,{'one continent':True,'lava':False,'mostly ocean':True})
  self.assertEqual(len(evaluate(reqs,m,'base')),1)
  self.assertFalse(evaluate([dict(requirement='x',metric='surface_fraction.missing',op='>',value=0)],m)[0]['passed'])
 def test_requirement_validation(self):
  for bad in [[],[dict(requirement='x',metric='nonsense',op='==',value=1)],[dict(requirement='x',metric='ocean_fraction',op='~',value=1)],[dict(requirement='x',metric='ocean_fraction',op='between',value=3)]]:
   with self.assertRaises(ValueError):validate_requirements(bad)

 def test_detached_solids_are_reported(self):
  v=shell(30,[(0,0)],25);self.assertEqual(measure(v,MATS,30)['structure']['pieces'],1)
  floating=v[:500].copy();floating[:,:3]=floating[:,:3]//3+[60,0,0]
  s=measure(np.vstack([v,floating]),MATS,30)['structure']
  self.assertEqual(s['pieces'],2);self.assertGreater(s['detached_fraction'],0)

if __name__=='__main__':unittest.main()
