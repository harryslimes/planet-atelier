import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from generator_engine import execute,validate_materials,geography
from server import validate_settings

class GeneratorTests(unittest.TestCase):
 def test_materials_are_open_not_a_fixed_palette(self):
  self.assertEqual(validate_materials([dict(name='arbitrary custom substance',color=[240,10,25],emission=.8)])[0]['emission'],.8)
  with self.assertRaises(ValueError):validate_materials([dict(name='x',color=[256,0,0])])
 def test_optional_constraints_and_resources(self):
  self.assertEqual(validate_settings({})['mode'],'recipes')
  self.assertEqual(validate_settings({})['token_budget'],1500000)
  self.assertEqual(validate_settings({})['time_limit'],3600)
  self.assertFalse(validate_settings({})['thinking'])
  self.assertEqual(validate_settings({'mode':'workspace'})['token_budget'],300000)
  self.assertEqual(validate_settings({})['constraints'],{})
  self.assertEqual(validate_settings({'constraints':{'continents':4,'ocean_percent':20}})['constraints']['continents'],4)
  for s in [{'token_budget':-1},{'constraints':{'continents':True}},{'extent':float('nan')},{'mode':'bad'}]:
   with self.assertRaises(ValueError):validate_settings(s)
 def test_generated_geometry_and_sandbox_isolation(self):
  sources={'shared.py':'','base.py':'def base(p,ctx):\n return .9-np.linalg.norm(p,axis=1),np.zeros(len(p),dtype=int)'}
  materials=[dict(name='custom',color=[240,10,25],emission=.8)]
  voxels=execute(sources,materials,12,{},timeout=20)
  self.assertGreater(len(voxels),1000)
  m=geography(voxels,materials,{'continents':4})
  self.assertTrue(m['passed']);self.assertFalse(m['constraints_passed'])
  for code in ["open('/etc/passwd').read()", "open('/work/base.py','w').write('overwrite')", "import socket\ns=socket.socket();s.settimeout(.1);s.connect(('127.0.0.1',8080))"]:
   with self.assertRaises(ValueError):execute({**sources,'shared.py':code},materials,12,{},timeout=20)
  with self.assertRaises(ValueError):execute({**sources,'base.py':'def base(p,ctx):\n return np.ones(len(p)),np.zeros(len(p),dtype=int)'},materials,12,{},timeout=20)
