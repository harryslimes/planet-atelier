#!/usr/bin/env python3
"""Short open-workspace run for debugging the harness, then a failure summary.

Keeps 8 concurrent workers but shrinks everything else (radius, assignments,
rounds, budgets) so a run takes minutes. Extra arguments are passed through to
the workshop, e.g.  debug_run.py --design "An ocean world" --thinking
"""
import collections,json,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PROFILE=['--workers','8','--max-tasks','4','--radius','64','--review-rounds','1','--base-attempts','3','--turns','3',
 '--budget','200000','--seconds','900','--reserve-seconds','150','--compile-timeout','120','--no-thinking','--plan-tokens','16384',
 '--design','Quad-continent, lava, desert, jungle, artic tundra.']


def classify(error):
 """Group a rejection message into a short cause label."""
 e=str(error)
 for label,pattern in [('boundary: geometry reaches execution cube','occupied boundary voxels'),('no visible effect','no visible effect'),
   ('broke base-stage check (own)','base-stage requirement checks \\(radius'),('broke base-stage check (combined with teammates)','Combined with modules teammates'),
   ('shared change reduced base checks','reduces passing base-stage'),('nondeterministic generator','not a deterministic function'),
   ('binary density field','appears binary'),('no tool call / wrong tool','Call \\w+ with its structured arguments'),('CPU time limit','CPU-time limit'),
   ('timeout','TimeoutExpired|timed out')]:
  if re.search(pattern,e):return label
 last=[l for l in e.strip().splitlines() if l.strip()][-1:] or ['?']
 m=re.match(r'\s*(\w+Error|\w+Exception)',last[0])
 return (m.group(1) if m else last[0][:50])+' (model code)'


def summarize(out):
 events=[json.loads(l) for l in (out/'events.jsonl').read_text().splitlines() if l.strip()]
 end=max(e['elapsed'] for e in events)
 print(f'\n== {out.name}: {end:.0f}s wall')
 marks=[(e['elapsed'],e['type']) for e in events if e['type'] in ('foundation_accepted','geography_plan_accepted','map_accepted','map_attempts_exhausted','base_released','review_round','workspace_reverted','modules_missing_after_build')]
 print('timeline:',', '.join(f'{t:.0f}s {k}' for t,k in marks))
 req=[e for e in events if e['type']=='request_finished'];tok=sum(e['completion_tokens'] for e in req)
 print(f'requests {len(req)}, output tokens {tok}, {tok/max(end,1):.0f} tok/s over wall, request errors {sum(bool(e.get("error")) for e in req)}')
 groups=collections.defaultdict(collections.Counter)
 for e in events:
  if e['type']=='invalid_detail':groups['worker commit'][classify(e['error'])]+=1
  elif e['type']=='geography_plan_rejected':groups['plan'][classify(e['error'])]+=1
  elif e['type']=='shared_code_rejected':groups['shared repair'][classify(e['error'])]+=1
  elif e['type']=='base_not_ready':groups['base gate']['; '.join(r['requirement'] for r in e['review'].get('failed_requirements',[])) or 'model review not ready']+=1
  elif e['type']=='module_quarantined':groups['quarantine'][classify(e['error'])]+=1
  elif e['type']=='map_drawn':groups['map rounds'][('error' if e.get('error') else f"checks {e['passed']}/{e['total']}"+(f" ({e['base_failed']} base failing)" if e.get('base_failed') else ''))]+=1
  elif e['type']=='module_kept':groups['kept unchanged'][e['job']]+=1
  elif e['type']=='unfinished_detail':groups['gave up'][('polish ' if e.get('polish') else '')+e['job']]+=1
 commits=sum(e['type']=='detail_commit' for e in events)
 print(f'worker commits accepted {commits}')
 for stage,counter in groups.items():
  print(f'{stage}: '+'; '.join(f'{n}x {k}' for k,n in counter.most_common()))
 rounds=[e for e in events if e['type']=='review_round']
 for r in rounds:print(f"round {r['iteration']}: checks {r['requirements_passed']}/{r['requirements_total']} scores {r['scores']}")
 planet=out/'planet.json'
 if planet.exists():
  b=json.loads(planet.read_text())['benchmark']
  print('final checks:',', '.join(f"{'PASS' if r['passed'] else 'FAIL'} {r['metric']}={r['actual']}" for r in b['requirement_results']))


def main():
 if len(sys.argv)>1 and sys.argv[1]=='--summarize':
  for p in sys.argv[2:]:summarize(Path(p))
  return
 ident='debug-'+time.strftime('%Y%m%d-%H%M%S');out=ROOT/'results/planet/debug'/ident;pub=ROOT/'planet/web/worlds'/ident/'planet.json'
 cmd=[sys.executable,str(ROOT/'planet/planetbench.py'),'--mode','workspace','--output',str(out),'--publish',str(pub),*PROFILE,*sys.argv[1:]]
 log=out.with_suffix('.log');out.parent.mkdir(parents=True,exist_ok=True)
 with log.open('wb') as f:code=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT).returncode
 print('exit',code,'log',log)
 if code:print(''.join(log.read_text(errors='replace').splitlines(True)[-3:]))
 if (out/'events.jsonl').exists():summarize(out)
 if pub.exists():print(f'view: http://127.0.0.1:8095/?world={ident}')


if __name__=='__main__':main()
