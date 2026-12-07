#!/usr/bin/env python3
"""Run a PlanetBench prompt suite sequentially through the dashboard server.

Launching through the server keeps every run visible on the live dashboard. The
suite index records settings, harness version and outcomes for each run; it is
rewritten after every run, so an interrupted suite can be resumed.
"""
import argparse,json,sys,time,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from world import atomic_json

ROOT=Path(__file__).resolve().parents[1];WEB=ROOT/'planet/web';RUNS=ROOT/'results/planet/dashboard'
TERMINAL={'complete','failed','interrupted'}


def call(server,path,body=None):
 req=urllib.request.Request(server+path,data=None if body is None else json.dumps(body).encode(),
  headers={} if body is None else {'Content-Type':'application/json','Origin':server})
 with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)


def outcome(run_id):
 """Summarise a finished run from its published artifacts; missing files mean the run failed."""
 row={}
 planet=WEB/'worlds'/run_id/'planet.json';perf=WEB/'worlds'/run_id/'performance.json'
 if not perf.exists():perf=RUNS/run_id/'performance.json'
 if planet.exists():
  w=json.loads(planet.read_text());b=w.get('benchmark',{})
  row.update(title=w.get('title'),voxels=w['metrics'].get('voxels'),requirements_passed=b.get('requirements_passed'),
   requirements=[dict(requirement=r['requirement'],passed=r['passed'],actual=r['actual']) for r in b.get('requirement_results',[])],
   self_scores={k:v.get('score') for k,v in (w.get('quality') or {}).get('criteria',{}).items() if isinstance(v,dict)},
   rounds=len(b.get('rounds',[])),harness=b.get('harness'),url=f'/?world={run_id}')
 if perf.exists():
  p=json.loads(perf.read_text());r=p.get('requests',{})
  row.update(wall_seconds=p.get('wall_seconds'),completion_tokens=r.get('completion_tokens'),prompt_tokens=r.get('prompt_tokens'),
   output_tokens_per_wall_second=r.get('output_tokens_per_wall_second'),peak_inflight=r.get('peak_inflight'),mean_inflight=r.get('mean_inflight_over_wall'))
 return row


def main():
 a=argparse.ArgumentParser();a.add_argument('suite',type=Path);a.add_argument('--server',default='http://127.0.0.1:8095')
 a.add_argument('--output',type=Path);a.add_argument('--override',default='{}',help='JSON settings applied to every run, e.g. {"thinking":true}')
 args=a.parse_args();suite=json.loads(args.suite.read_text());override=json.loads(args.override)
 out=args.output or RUNS/(suite['name']+'-'+time.strftime('%Y%m%d-%H%M%S')+'.json')
 index=json.loads(out.read_text()) if out.exists() else dict(suite=suite,override=override,runs=[])
 done={(r['prompt'],r['seed']) for r in index['runs'] if r.get('status') in TERMINAL}
 for prompt in suite['prompts']:
  for seed in suite['seeds']:
   if (prompt['id'],seed) in done:continue
   while call(args.server,'/api/status').get('status') not in TERMINAL|{'idle'}:time.sleep(10)
   settings={**suite['settings'],**override,'instructions':prompt['text'],'seed':seed}
   run=call(args.server,'/api/builds',settings);print(prompt['id'],seed,run['id'],flush=True)
   while True:
    time.sleep(10)
    s=call(args.server,'/api/status')
    if s.get('id')==run['id'] and s.get('status') in TERMINAL:break
   index['runs'].append(dict(prompt=prompt['id'],seed=seed,run_id=run['id'],status=s['status'],error=str(s.get('error') or '')[-500:],settings=settings,**outcome(run['id'])))
   atomic_json(out,index);print(' ',s['status'],flush=True)
 print(out)


if __name__=='__main__':main()
