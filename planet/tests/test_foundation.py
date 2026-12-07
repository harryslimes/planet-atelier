import json,sys,tempfile,unittest,time
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import foundation
from foundation_contract import validate
from generator_engine import execute,surface_delta
from workshop import Workshop

class FoundationTests(unittest.TestCase):
 def test_provided_contract(self):self.assertTrue(validate(foundation)['passed'])
 def test_contract_rejects_degrees_and_binary_density(self):
  for name,bad in [('angular_distance',lambda p,a,b:foundation.angular_distance(p,a,b)*180/3.141592653589793),('sphere',lambda p,*a,**kw:(foundation.sphere(p,*a,**kw)>0).astype(float))]:
   proxy=SimpleNamespace(**{k:getattr(foundation,k) for k in dir(foundation) if not k.startswith('_')});setattr(proxy,name,bad)
   with self.assertRaises(ValueError):validate(proxy)
 def test_foundation_runs_in_sandbox_and_invalid_inherited_is_rejected(self):
  source=Path(foundation.__file__).read_text();sources={'foundation.py':source,'shared.py':'','base.py':'def base(p,ctx):\n return foundation.sphere(p,.8),np.zeros(len(p),dtype=int)'}
  palette=[dict(name='custom',color=[100,100,100])]
  before=execute(sources,palette,12,{},timeout=20)
  after=execute({**sources,'module-000.py':'def apply(p,d,m,ctx):\n return foundation.subtract(d,foundation.sphere(p,.3,(.7,0,0))),m'},palette,12,{},timeout=20)
  delta=surface_delta(before,after,palette,12);self.assertGreater(delta['added']+delta['removed'],0)
  self.assertEqual(surface_delta(before,before,palette,12)['recolored'],0)
  with self.assertRaisesRegex(ValueError,'binary/constant'):execute({**sources,'base.py':'def base(p,ctx):\n return (np.linalg.norm(p,axis=1)<.8).astype(float),np.zeros(len(p),dtype=int)'},palette,12,{},timeout=20)
  with self.assertRaises(ValueError):execute({**sources,'foundation.py':source+'\ndef sphere(p,*args,**kw): return np.ones(len(p))'},palette,12,{},timeout=20)
 def test_inherited_requires_actual_foundation(self):
  w=Workshop.__new__(Workshop);w.args=SimpleNamespace(foundation='inherited');w.library=[]
  with self.assertRaisesRegex(ValueError,'containing foundation.py'):w.prepare_foundation()

 def test_inherited_runs_same_contract_and_preserves_source(self):
  with tempfile.TemporaryDirectory() as directory:
   w=Workshop.__new__(Workshop);w.args=SimpleNamespace(foundation='inherited',generator_timeout=20)
   source=Path(foundation.__file__).read_text();w.library=[dict(name='foundation.py',source=source)];w.library_origin={'origin':'prior-test','creation_metrics':{'completion_tokens':123}}
   w.out=Path(directory);w.sources={};w.modules={};w.records=[];w.compile_seconds=0;w.budget=SimpleNamespace(deadline=time.monotonic()+30);w.event=lambda **event:None
   w.prepare_foundation()
   self.assertEqual(w.sources['foundation.py'],source)
   self.assertEqual(w.foundation_info['origin'],w.library_origin)
   self.assertEqual(w.foundation_info['creation_cost']['completion_tokens'],0)
   self.assertTrue(w.foundation_info['contract_passed'])
