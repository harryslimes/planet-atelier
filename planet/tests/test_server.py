import json,sys,threading,unittest,urllib.error,urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Handler

class FakeManager:
 def __init__(self):self.started=False;self.queue=[]
 def submit(self,settings):
  if not self.started:self.started=True;return dict(started=True,run={'id':'test','settings':settings})
  self.queue.append(dict(id='job-1',settings=settings));return dict(started=False,job=self.queue[-1],position=len(self.queue))
 def request_stop(self,run_id):
  if run_id!='test':raise KeyError(run_id)
 def remove_queued(self,job_id):
  if not any(j['id']==job_id for j in self.queue):raise KeyError(job_id)
  self.queue=[j for j in self.queue if j['id']!=job_id]

class ApiTests(unittest.TestCase):
 def test_launch_queue_stop_and_origin_validation(self):
  server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.manager=FakeManager();thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
  def post(data,origin,path='/api/builds'):
   req=urllib.request.Request(base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Origin':origin})
   try:
    with urllib.request.urlopen(req) as r:return r.status,json.load(r)
   except urllib.error.HTTPError as e:return e.code,json.load(e)
  try:
   self.assertEqual(post({},'http://example.com')[0],403)
   self.assertEqual(post({'workers':9},base)[0],400)
   self.assertEqual(post({'target_voxels':480000,'instructions':'Wetlands'},base)[0],202)
   status,body=post({},base);self.assertEqual(status,202);self.assertFalse(body['started']);self.assertEqual(body['position'],1)
   self.assertEqual(post({},base,'/api/builds/test/stop')[0],202)
   self.assertEqual(post({},base,'/api/builds/other/stop')[0],404)
   self.assertEqual(post({},'http://example.com','/api/builds/test/stop')[0],403)
   self.assertEqual(post({},base,'/api/queue/job-1/remove')[0],200)
   self.assertEqual(post({},base,'/api/queue/job-1/remove')[0],404)
  finally:server.shutdown();server.server_close();thread.join()
