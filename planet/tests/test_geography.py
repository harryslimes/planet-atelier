import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geography import validate_plan,measurements,terrain_field,sample_grid
from world import make_world,validate_edit,compile_world


def planned_world():
    w=make_world(radius=16,subdivisions=1)
    plan=validate_plan(dict(title='Three continents',brief='Ocean world',continents=[dict(name=f'Continent {i}',longitude=lon,latitude=lat,width=.7,stretch=.1,rotation=30*i,character='grassland') for i,(lon,lat) in enumerate([(-120,15),(0,-15),(120,20)])]))
    w['geography']=plan;return w

class GeographyTests(unittest.TestCase):
    def test_long_agent_brief_is_preserved(self):
        plan=copy.deepcopy(planned_world()['geography'])
        plan['brief']='Detailed geography. '*200
        self.assertEqual(validate_plan(plan)['brief'],plan['brief'])
        plan['brief']=' '
        with self.assertRaises(ValueError):validate_plan(plan)
    def test_area_and_dateline_connected_landmasses(self):
        w=planned_world();m=measurements(w)
        self.assertTrue(m['passed'],m);self.assertEqual(m['major_landmasses'],3)
        # Rotate all continents: metrics must not depend on longitude wrap.
        for c in w['geography']['continents']:
            x,y,z=c['center'];c['center']=[-z,y,x]
        self.assertEqual(measurements(w)['major_landmasses'],3)
    def test_overlapping_features_do_not_stack_or_destroy_oceans(self):
        w=planned_world();p,_,_=sample_grid(30,60)
        feature=dict(name='Ridge',kind='mountain',biome='forest',u=.5,v=.5,width=.65,height=7)
        edit=validate_edit(w,0,dict(features=[feature],references=[],note=''),w)
        w['regions'][0].update(edit);one=terrain_field(w,p)[0]
        w['regions'][0]['features']*=100;many=terrain_field(w,p)[0]
        self.assertLessEqual(float(many.max()),w['radius']*1.162+1e-5)
        self.assertTrue(np.array_equal(one>=w['radius'],many>=w['radius']))
        signed=terrain_field(w,p)[2]
        self.assertTrue(np.all(many[signed<0]<w['radius']))
        self.assertTrue(measurements(w)['checks']['ocean_coverage'])
    def test_broad_plateaus_preserve_height_and_global_climate(self):
        w=planned_world();p,_,_=sample_grid(30,60)
        for r in w['regions']:
            f=dict(name='Broad shelf',kind='plateau',biome='wetland',u=.5,v=.5,width=.65,height=1.2)
            r.update(validate_edit(w,r['id'],dict(features=[f],references=[],note=''),w))
        h=terrain_field(w,p)[0]
        self.assertLess(float(h.max()),w['radius']*1.093)
        self.assertTrue(measurements(w)['checks']['continent_characters'])
    def test_reject_invalid_plan_and_compile_with_measured_checks(self):
        w=planned_world();bad=copy.deepcopy(w['geography']);bad['continents'][0]['width']=float('nan')
        with self.assertRaises(ValueError):validate_plan(bad)
        with tempfile.TemporaryDirectory() as d:
            m=compile_world(w,Path(d)/'planet.json')
            self.assertTrue(m['geography']['passed']);self.assertGreater(m['voxels'],2000)

class PublicationGateTests(unittest.TestCase):
    def test_global_rejection_preserves_published_artifact(self):
        import contextlib,io,json
        from run import Team,parser
        with tempfile.TemporaryDirectory() as d:
            published=Path(d)/'published.json';published.write_text('{"original":true}')
            args=parser().parse_args(['--output',d+'/run','--publish',str(published),'--radius','16','--subdivisions','1'])
            team=Team(args);team.world=planned_world()
            for r in team.world['regions']:
                feature=dict(name='Lowland',kind='plateau',biome='grassland',u=.5,v=.5,width=.2,height=1)
                r.update(validate_edit(team.world,r['id'],dict(features=[feature],references=[],note=''),team.world),phase='review')
            team.world['global_review']={'approved':False}
            with contextlib.redirect_stdout(io.StringIO()):team.finish()
            self.assertEqual(json.loads(published.read_text()),{'original':True})
            self.assertTrue(json.loads((team.out/'planet.json').read_text())['metrics']['geography']['passed'])

if __name__=='__main__':unittest.main()
