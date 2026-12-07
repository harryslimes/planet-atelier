"""Combine recorded invocations without hiding failed attempts or intervention time."""
import argparse,copy,json
from collections import Counter
from pathlib import Path
from performance import request_stats,distribution
from world import atomic_json


def combine(paths):
 reports=[json.loads((p/'performance.json').read_text()) for p in paths]
 result=copy.deepcopy(reports[-1]);records=[];samples=[];offset=0.;events=Counter()
 for path,report in zip(paths,reports):
  for f in sorted(path.glob('request-*.json')):
   r=json.loads(f.read_text());r['start']+=offset;records.append(r)
  gpu=path/'gpu-samples.jsonl'
  if gpu.exists():samples.extend(json.loads(line) for line in gpu.read_text().splitlines())
  offset+=report['wall_seconds'];events.update(report['events'])
 result.update(scope='sum of recorded invocation wall times; excludes external debugging/waiting time; includes the failed build and its continuation',wall_seconds=offset,
  requests=request_stats(records,offset),events=dict(events),started_utc=reports[0]['started_utc'],
  invocations=[dict(path=str(p),status=r['status'],wall_seconds=r['wall_seconds'],source_sha256=r['source_sha256'],config=r['config']) for p,r in zip(paths,reports)],
  phases={str(p.name)+' / '+k:v for p,r in zip(paths,reports) for k,v in r['phases'].items()},
  external_interventions=['Between invocations, retry feedback was changed to include the rejected proposal and resume was enabled for unfinished regions. No terrain recipes were manually edited.'],
  frozen_harness_score=False)
 for idx,device in result['gpu']['devices'].items():
  rows=[s for s in samples if s['index']==idx];device['samples']=len(rows)
  for key in ['memory_used_mib','gpu_util_percent','memory_util_percent','power_watts','temperature_c']:
   device[key]=distribution([r[key] for r in rows if r[key] is not None])
 result['gpu']['errors']=[e for r in reports for e in r['gpu']['errors']]
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runs',nargs='+',type=Path);p.add_argument('--output',required=True,type=Path);args=p.parse_args();atomic_json(args.output,combine(args.runs))
