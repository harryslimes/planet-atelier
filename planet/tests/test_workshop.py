import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workshop import Workshop,library_page,tool_result,PolishTracker

class WorkshopTests(unittest.TestCase):
 def test_large_library_pages_roundtrip(self):
  source='arbitrary reusable source\n'*4000
  library=[dict(name='shared.py',source=source)]
  parts=[];offset=0
  while offset is not None:
   page=library_page(library,'shared.py',offset,12000);parts.append(page['source']);offset=page['next_offset']
  self.assertEqual(''.join(parts),source)
  for offset,length in [(-1,10),(0,12001),(len(source)+1,1)]:
   with self.assertRaises(ValueError):library_page(library,'shared.py',offset,length)
 def test_native_results_match_call(self):
  message={'content':None,'tool_calls':[{'id':'call-7','type':'function','function':{'name':'read_library_source','arguments':'{}'}}]}
  history=tool_result(message,{'source':'example'})
  self.assertEqual(history[1]['tool_call_id'],history[0]['tool_calls'][0]['id'])
  self.assertEqual(json.loads(history[1]['content'])['source'],'example')
 def test_shared_repair_validates_combined_sources_and_retains_old_on_error(self):
  with tempfile.TemporaryDirectory() as directory:
   w=Workshop.__new__(Workshop);w.args=SimpleNamespace(turns=2,design='original prompt',extent=1.3,radius=64,tokens=100)
   w.sources={'base.py':'old base','shared.py':'old helpers'};w.modules={'module-000.py':'worker code'};w.materials=[];w.constraints={};w.out=Path(directory);w.records=[];w.requirement_status=[];w.last_measurement=None;w.requirements=[]
   events=[];attempts=[];w.event=lambda **kw:events.append(kw);w.save_sources=lambda:None
   def request(messages,*args):
    index=len(w.records);w.records.append({})
    if index==1:self.assertEqual(json.loads(messages[-1]['content'])['status'],'error')
    return {'tool_calls':[{'id':str(index),'type':'function','function':{'name':'write_shared_generator','arguments':json.dumps(dict(base_source='bad' if index==0 else 'new base',shared_source='new helpers',description='model repair'))}}]}
   w.request=request
   def render(sources,*args):
    attempts.append(sources.copy());self.assertEqual(w.sources['base.py'],'old base')
    if sources['base.py']=='bad':raise ValueError('invalid geometry')
   w.render_sources=render
   self.assertTrue(w.repair_shared({'repair_shared':True},[]))
   self.assertEqual(w.sources['base.py'],'new base');self.assertEqual(w.modules['module-000.py'],'worker code')
   self.assertEqual(attempts[1]['module-000.py'],'worker code')
   archive=json.loads(next((w.out/'revisions').glob('shared-*.json')).read_text())
   self.assertEqual(archive['before']['base.py'],'old base')
   self.assertEqual(events[-1]['type'],'shared_code_commit')

 def test_assemble_quarantines_crashing_module(self):
  import threading
  w=Workshop.__new__(Workshop);w.args=SimpleNamespace(compile_workers=2,compile_timeout=10);w.sources={'base.py':'b'};w.modules={'module-000.py':'ok','module-001.py':'bad'};w.quarantined={}
  w.lock=threading.Lock();events=[];w.event=lambda **kw:events.append(kw);w.save_sources=lambda:None
  def render(sources,radius,limit,**kw):
   if 'module-001.py' in sources:raise ValueError('Traceback\n  File "module-001.py", line 3, in apply\nValueError: broadcast')
   return 'voxels'
  w.render_sources=render
  self.assertEqual(w.assemble(64),'voxels')
  self.assertEqual(list(w.modules),['module-000.py']);self.assertEqual(w.quarantined['module-001']['source'],'bad')
  self.assertEqual(events[-1]['type'],'module_quarantined')
  def fail(*a,**kw):raise ValueError('base.py failed')
  w.render_sources=fail
  with self.assertRaises(ValueError):w.assemble(64)

 def test_polish_only_finished_modules_while_required_jobs_remain(self):
  import threading
  jobs=[dict(id='module-000'),dict(id='module-001')];modules={'module-000.py':'a','module-001.py':'b'}
  t=PolishTracker(jobs,modules,threading.Lock())
  t.start(jobs[0]);t.start(jobs[1]);self.assertIsNone(t.polish_job())
  t.finish(jobs[0],False);job=t.polish_job();self.assertEqual(job['id'],'module-000')
  self.assertIsNone(t.polish_job())  # the only finished module is already being polished
  t.finish(job,True);t.finish(jobs[1],False);self.assertIsNone(t.polish_job())  # no required work left
