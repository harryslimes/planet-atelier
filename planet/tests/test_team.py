import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import Team, parser

class MockHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        request=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if not request.get('tools'):
            message={'role':'assistant','content':json.dumps({'title':'Test','brief':'Rocky sphere'})}
        else:
            # Force one failed tool validation before a corrected commit.
            retry='Latest tool result:' in json.dumps(request['messages'])
            feature=dict(name='Test ridge',kind='mountain',biome='forest',u=.5,v=.5,width=.3,height=2 if retry else 100)
            edit=dict(features=[feature],references=[],note='Test')
            message={'role':'assistant','content':None,'tool_calls':[{'id':'call1','type':'function','function':{'name':'commit_region','arguments':json.dumps(edit)}}]}
        body=json.dumps({'choices':[{'message':message}],'usage':{'prompt_tokens':50,'completion_tokens':50}}).encode()
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

class TeamTests(unittest.TestCase):
    def test_feedback_retry_and_immutable_request_archive(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),MockHandler)
        thread=threading.Thread(target=server.serve_forever);thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                args=parser().parse_args(['--output',d+'/run','--workers','2','--subdivisions','1','--radius','12','--no-review','--endpoint',f'http://127.0.0.1:{server.server_port}'])
                team=Team(args);m=team.run()
                self.assertEqual(m['built_regions'],6);self.assertEqual(m['invalid_edits'],6)
                first=json.loads((Path(d)/'run/request-0001.json').read_text())
                self.assertEqual(len(first['request']['messages']),2)
                self.assertEqual(m['requests'],13)
        finally:server.shutdown();thread.join();server.server_close()
    def test_unavailable_endpoint_produces_partial_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            args=parser().parse_args(['--output',d+'/run','--workers','2','--subdivisions','1','--radius','12','--no-review','--endpoint','http://127.0.0.1:1'])
            m=Team(args).run()
            self.assertEqual(m['built_regions'],0);self.assertEqual(m['request_errors'],6)
            self.assertEqual(json.loads((Path(d)/'run/planet.json').read_text())['status'],'partial')

if __name__=='__main__':unittest.main()
