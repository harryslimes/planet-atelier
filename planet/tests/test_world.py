import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import *
from run import Budget

class WorldTests(unittest.TestCase):
    def edit(self):return dict(features=[dict(name='Ridge',kind='mountain',biome='forest',u=.8,v=.5,width=.5,height=3)],references=[],note='hello')
    def test_neighbors_reciprocal_across_all_faces(self):
        for n in [1,2,3,6]:
            rs=regions(n)
            for r in rs:
                self.assertEqual(len(r['neighbors']),4)
                self.assertEqual(locate(r['center'],n),r['id'])
                for q in r['neighbors']:self.assertIn(r['id'],rs[q]['neighbors'])
    def test_reject_invalid_and_foreign_references(self):
        w=make_world();e=self.edit()
        for key,value in [('u',1.1),('height',float('nan')),('biome','made-up'),('width',0)]:
            wrong=copy.deepcopy(e);wrong['features'][0][key]=value
            with self.assertRaises(ValueError):validate_edit(w,0,wrong,w)
        e['references']=[0]
        with self.assertRaises(ValueError):validate_edit(w,0,e,w)
        e['references']=w['regions'][0]['neighbors'][:1]
        with self.assertRaises(ValueError):validate_edit(w,0,e,w)
    def test_compile_is_deterministic_unique_and_exposed(self):
        w=make_world(radius=12,subdivisions=1)
        w['regions'][0].update(validate_edit(w,0,self.edit(),w))
        with tempfile.TemporaryDirectory() as d:
            a=compile_world(w,Path(d)/'a.json');b=compile_world(w,Path(d)/'b.json')
            self.assertEqual(a,b)
            data=json.loads((Path(d)/'a.json').read_text());positions=[tuple(v[:3]) for v in data['voxels']]
            self.assertEqual(len(set(positions)),len(positions));self.assertGreater(len(positions),1000)
            self.assertTrue(all(0<=v[3]<len(COLORS) and 0<=v[4]<6 for v in data['voxels']))
    def test_budget_reserves_concurrent_work(self):
        b=Budget(100,10)
        self.assertTrue(b.reserve(60));self.assertFalse(b.reserve(60));self.assertEqual(b.remaining,40)
        b.deadline=0;self.assertFalse(b.reserve(1))
    def test_reference_does_not_imply_geometric_connection(self):
        w=make_world(subdivisions=1)
        for r in w['regions']:r.update(validate_edit(w,r['id'],self.edit(),w))
        w['regions'][0]['references']=[2]
        self.assertEqual(coordination_metrics(w)['cited_neighbor_links'],1)
        self.assertEqual(coordination_metrics(w)['spatially_supported_links'],0)

if __name__=='__main__':unittest.main()
