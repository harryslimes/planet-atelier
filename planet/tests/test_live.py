import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from live import LiveRun
from server import validate_settings

class LiveTests(unittest.TestCase):
 def test_partial_events_reconnect_and_agent_totals(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'events.jsonl';a={'type':'request_started','elapsed':1,'request_id':0,'tag':{'worker':0,'job':'patch-001'}}
   b={'type':'request_finished','elapsed':3,'request_id':0,'tag':{'worker':0},'completion_tokens':80,'prompt_tokens':12,'error':None}
   p.write_text(json.dumps(a)+'\n'+json.dumps(b)[:20]);live=LiveRun(d,2)
   s=live.refresh(4);self.assertEqual(s['active_requests'],1);self.assertEqual(s['output_tokens'],0)
   with p.open('a') as f:f.write(json.dumps(b)[20:]+'\n')
   s=live.refresh(5);self.assertEqual(s['output_tokens'],80);self.assertEqual(s['active_requests'],0);self.assertEqual(s['tps'],16)
   self.assertEqual(sum(a['tokens'] for a in s['agents']),s['output_tokens'])
   self.assertEqual(live.refresh(6)['output_tokens'],80)
   self.assertEqual(LiveRun(d,2).refresh(6)['output_tokens'],80)
   self.assertEqual(live.refresh(20)['tps'],0)
 def test_exhausted_review_keeps_built_tile(self):
  with tempfile.TemporaryDirectory() as d:
   live=LiveRun(d,1)
   live.consume(dict(type='invalid_detail',elapsed=1,worker=0,job='patch-001'))
   live.consume(dict(type='unfinished_detail',elapsed=2,job='patch-001',review=True))
   self.assertEqual(live.jobs['patch-001'],'built')
   self.assertEqual(live.refresh(3,True)['unfinished_reviews'],1)
 def test_settings_and_command_input_boundaries(self):
  self.assertEqual(validate_settings({'target_voxels':480000})['radius'],205)
  self.assertEqual(validate_settings({'target_voxels':750000})['radius'],256)
  prompt='A crater world; $(touch /tmp/should-not-exist)'
  self.assertEqual(validate_settings({'instructions':prompt})['instructions'],prompt)
  for data in [{'target_voxels':True},{'target_voxels':1000},{'workers':9},{'seed':-1},{'endpoint':'evil'},{'instructions':False}]:
   with self.assertRaises(ValueError):validate_settings(data)
