import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from performance import request_stats,distribution

class PerformanceTests(unittest.TestCase):
 def test_overlapping_requests_use_union_not_summed_latency(self):
  def r(start,seconds,tokens):return dict(start=start,seconds=seconds,response={'usage':{'completion_tokens':tokens,'prompt_tokens':10},'choices':[{'finish_reason':'stop'}]})
  m=request_stats([r(1,4,40),r(3,4,60),dict(start=8,seconds=1,error='timeout')],10)
  self.assertEqual(m['request_active_seconds'],7)
  self.assertEqual(m['output_tokens_per_wall_second'],10)
  self.assertAlmostEqual(m['output_tokens_per_request_active_second'],100/7)
  self.assertEqual(m['peak_inflight'],2)
  self.assertEqual(m['mean_inflight_over_wall'],.9)
  self.assertEqual(m['seconds_by_inflight'],{'0':3.,'1':5.,'2':2.})
  self.assertEqual(m['successful'],2);self.assertEqual(m['errors'],1)
 def test_empty_and_percentiles(self):
  self.assertIsNone(distribution([])['p95'])
  self.assertEqual(distribution([1,3])['p50'],2)
  self.assertEqual(request_stats([],5)['seconds_by_inflight'],{'0':5.})

if __name__=='__main__':unittest.main()
