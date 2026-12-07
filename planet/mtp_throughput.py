#!/usr/bin/env python3
"""Compare MTP draft widths, keeping the largest fitting eight-agent context."""
import copy,json,sys
from pathlib import Path
from experiment import ROOT,snapshot,start,stop,current_argv
from throughput import wave
from world import atomic_json

def main():
 out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
 saved=snapshot();atomic_json(out/'original-service.json',saved);allowed=[saved['argv']];rows=[];keep=False;chosen=None
 long=[json.loads((ROOT/f'results/planet/plain-active8/nvfp4-65536/lane-{i}-request.json').read_text()) for i in range(8)]
 short=[json.loads((ROOT/f'results/planet/token-throughput-v2/chunk1024-short-c8/lane-{i}-request.json').read_text()) for i in range(8)]
 def launch(context,k):
  argv=list(saved['argv'])
  for flag in ['--spec','--draft-tokens']:
   if flag in argv:
    i=argv.index(flag);del argv[i:i+2]
  if '--lm-head-draft' in argv:argv.remove('--lm-head-draft')
  argv[argv.index('--max-context')+1]=str(context);argv[argv.index('--kv-capacity')+1]=str(context*8)
  log=out/f'mtp{k}-{context}-requests.jsonl';argv[argv.index('--request-log-jsonl')+1]=str(log)
  argv+=['--spec','mtp','--draft-tokens',str(k),'--lm-head-draft'];allowed.append(argv)
  atomic_json(out/f'mtp{k}-{context}-command.json',argv)
  start(saved,argv,out/f'mtp{k}-{context}-server.log');return argv,log
 def run(name,bodies,context,k,log):
  r=wave(out/name,bodies,log);r.update(context_limit=context,draft_tokens=k,workload=name);rows.append(r);atomic_json(out/'results.json',rows);return r
 try:
  stop(allowed)
  for context in [65536,57344,49152]:
   try:argv,log=launch(context,3);chosen=(context,argv,log);break
   except Exception as e:
    atomic_json(out/f'failure-{context}.json',{'error':str(e)});print('STARTUP FAILED',context,str(e),flush=True);stop(allowed)
  if chosen is None:raise RuntimeError('MTP3 did not fit the tested large contexts')
  context,argv,log=chosen
  for c in [1,8]:run(f'mtp3-short-c{c}',short[:c],context,3,log)
  sustained=copy.deepcopy(short)
  for b in sustained:
   b['max_tokens']=8192
   b['messages'][1]['content'][0]['text']+='\nAfter the exact JSON receipt, write a very extensive implementation handbook of at least 12000 words, with 200 detailed numbered sections and Python code examples. Continue until the output limit; do not conclude early.'
  run('mtp3-sustained-c8',sustained,context,3,log)
  if context==65536:
   r=run('mtp3-long-c8',long,context,3,log)
   validated=r['successful']==8 and r['max_running']==8
  else:
   # Keep early/middle/late records while deleting only background records to fit.
   for b in long:
    t=b['messages'][1]['content'][0]['text'];blocks=t.split('### ')
    budget=context/65536*.95;ordinary=[i for i,v in enumerate(blocks) if v.startswith('RECORD_')]
    # Actual corpus labels may vary: remove non-target blocks evenly across corpus.
    ordinary=[i for i,v in enumerate(blocks) if i>0 and not v.startswith('TARGET_') and 'Start with one compact' not in v]
    remove=set(ordinary[::max(2,int(1/(1-budget)))])
    b['messages'][1]['content'][0]['text']=blocks[0]+''.join('### '+v for i,v in enumerate(blocks[1:],1) if i not in remove)
   r=run('mtp3-long-c8',long,context,3,log);validated=r['successful']==8 and r['max_running']==8
  # Compare draft width 1 on the same short request wave before choosing live profile.
  stop(allowed);argv1,log1=launch(context,1)
  r1=run('mtp1-short-c8',short,context,1,log1)
  r3=next(r for r in rows if r['workload']=='mtp3-short-c8')
  # Keep MTP3 after its sustained and long-context validation; MTP1 remains a measured alternative.
  stop(allowed)
  if validated:
   start(saved,argv,out/'live-server.log');keep=True
 finally:
  if not keep:
   stop(allowed);start(saved,saved['argv'],out/'restored-server.log')
  atomic_json(out/'final-service.json',{'argv':current_argv(),'mtp_enabled':keep,'matches_original':current_argv()==saved['argv']})

if __name__=='__main__':main()
