#!/usr/bin/env python3
"""Durable sequential queue of local-agent planets, with an atomic web gallery."""
import argparse,json,subprocess,sys,time
from pathlib import Path
from world import atomic_json
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);args=p.parse_args()
 manifest=Path(args.manifest).resolve();catalog=json.loads(manifest.read_text())
 for entry in catalog['worlds']:
  if entry.get('status') not in ['queued','building']:continue
  entry.update(status='building',started=time.time());atomic_json(manifest,catalog)
  base=ROOT/'results/planet'/entry['id'];accepted=False
  for attempt in range(2):
   out=base if attempt==0 else base.with_name(base.name+'-retry')
   if out.exists():
    # Never overwrite a previous run. Resume only by validating its final artifact.
    candidate=out/'planet.json'
    if candidate.exists():
     artifact=json.loads(candidate.read_text())
     if artifact.get('status')=='complete' and artifact.get('global_review',{}).get('approved') and artifact.get('metrics',{}).get('geography',{}).get('passed'):
      atomic_json(ROOT/'planet/web'/entry['artifact'],artifact);accepted=True;break
    continue
   cmd=[sys.executable,str(ROOT/'planet/run_geography.py'),'--output',str(out),'--workers','8','--subdivisions','3','--radius','64',
        '--tokens','750','--turns','5','--budget','260000','--seconds','1200','--seed',str(entry['seed']+attempt*1000),
        '--design',entry['design'],'--publish',str(ROOT/'planet/web'/entry['artifact'])]
   log=base.with_suffix(f'.attempt-{attempt}.log');log.parent.mkdir(parents=True,exist_ok=True)
   entry['attempt']=attempt+1;atomic_json(manifest,catalog)
   try:
    with log.open('w') as f:result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=1500)
    artifact_path=ROOT/'planet/web'/entry['artifact']
    if result.returncode==0 and artifact_path.exists():accepted=True;break
    entry['last_error']=f'Attempt {attempt+1} did not pass; see {log.name}'
   except subprocess.TimeoutExpired:entry['last_error']=f'Attempt {attempt+1} exceeded 25-minute limit'
  entry['finished']=time.time()
  if accepted:
   artifact=json.loads((ROOT/'planet/web'/entry['artifact']).read_text())
   entry.update(status='ready',title=artifact['title'],ocean_fraction=artifact['metrics']['geography']['ocean_fraction'],
                major_landmasses=artifact['metrics']['geography']['major_landmasses'],seconds=artifact['metrics']['seconds'])
  else:entry['status']='needs-repair'
  atomic_json(manifest,catalog)
  print(json.dumps(entry),flush=True)
 catalog['finished']=time.time();atomic_json(manifest,catalog)

if __name__=='__main__':main()
