"""Small browser harness: one persistent CPU-rendered WebGL browser, bounded images."""
import base64
import json
import os
import select
import subprocess
import threading
from pathlib import Path

class Browser:
    def __init__(self,url):
        self.url=url;self.lock=threading.Lock()
        self.process=subprocess.Popen([os.environ.get('PLANET_NODE','node'),str(Path(__file__).with_name('browser-tool.cjs'))],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
    def inspect(self,artifact,center,output,overview=False,detail=False):
        with self.lock:
            request=dict(overview=overview,detail=detail,url=self.url,artifact=str(Path(artifact).resolve()),center=center,output=str(Path(output).resolve()))
            self.process.stdin.write(json.dumps(request)+'\n');self.process.stdin.flush()
            ready,_,_=select.select([self.process.stdout],[],[],45)
            if not ready:raise TimeoutError('WebGL browser capture timed out')
            line=self.process.stdout.readline()
            if not line:raise RuntimeError('WebGL browser process exited')
            result=json.loads(line)
            if result.get('error'):raise RuntimeError(result['error'])
            return 'data:image/png;base64,'+base64.b64encode(Path(output).read_bytes()).decode()
    def close(self):
        self.process.stdin.close()
        try:self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
        self.process.stdout.close();self.process.stderr.close()
