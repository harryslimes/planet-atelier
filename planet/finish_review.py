#!/usr/bin/env python3
"""Explicit, bounded continuation of reviews stopped by a previous run's budget."""
import argparse
import copy
import json
import queue
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from browser import Browser
from run import Team
from world import atomic_json, compile_world, coordination_metrics

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path);p.add_argument('--output',required=True);p.add_argument('--publish',default='planet/web/planet.json')
p.add_argument('--budget',type=int,default=12000)
a=p.parse_args()
config=json.loads((a.source/'config.json').read_text());config.update(output=a.output,publish=a.publish,budget=a.budget,seconds=240)
team=Team(SimpleNamespace(**config));team.world=json.loads((a.source/'world.json').read_text())
previous=copy.deepcopy(team.world['metrics']);pending=[r['id'] for r in team.world['regions'] if r.get('phase')!='review']
if not pending:raise SystemExit('No unfinished reviews')
team.world['status']='review';team.progress();snapshot=copy.deepcopy(team.world)
atomic_json(team.out/'before-review.json',snapshot);compile_world(snapshot,team.out/'review-scene.json')
q=queue.Queue()
for rid in pending:q.put(rid)
team.browser=Browser(config['browser_url'])
try:
    with ThreadPoolExecutor(max_workers=min(config['workers'],len(pending))) as pool:
        futures=[pool.submit(team.work,w,q,snapshot,'review') for w in range(min(config['workers'],len(pending)))]
        for f in futures:f.result()
finally:team.browser.close()
usage=[r.get('response',{}).get('usage',{}) for r in team.records]
commits=[e for e in team.events if e['type']=='commit']
metrics={**previous,'continuation_of':str(a.source.resolve()),'continuation_regions':pending,
         'additional_reserved_budget':a.budget-team.budget.remaining,
         'initial_limit_stops':sum('budget/deadline exhausted' in str(e) for e in [json.loads(l) for l in (a.source/'events.jsonl').read_text().splitlines()]),
         'continuation_seconds':time.monotonic()-team.started}
for key in ['completion_tokens','prompt_tokens']:
    metrics[key]+=sum(u.get(key,0) for u in usage)
metrics['initial_recorded_request_errors']=previous['request_errors']
metrics['request_errors']-=metrics['initial_limit_stops']
metrics['limit_stops']=metrics['initial_limit_stops']
metrics['seconds']+=metrics['continuation_seconds'];metrics['requests']+=len(team.records)
metrics['reserved_output_tokens']+=metrics['additional_reserved_budget']
metrics['browser_inspections']+=sum(e['type']=='browser_inspection' for e in team.events)
metrics['review_commits']+=len(commits)
metrics['invalid_edits']+=sum(e['type']=='invalid' for e in team.events)
metrics['request_errors']+=sum(e['type']=='request_error' for e in team.events)
metrics['max_prompt_tokens']=max([metrics['max_prompt_tokens']]+[u.get('prompt_tokens',0) for u in usage])
metrics['mean_prompt_tokens']=metrics['prompt_tokens']/metrics['requests']
metrics['output_tokens_per_second']=metrics['completion_tokens']/metrics['seconds']
metrics['valid_regions_per_second']=len(team.world['regions'])/metrics['seconds']
for e in commits:
    key=str(e['worker']);metrics['commits_per_worker'][key]=metrics['commits_per_worker'].get(key,0)+1
metrics['after_review']=coordination_metrics(team.world)
team.world['metrics']=metrics
team.world['status']='complete' if all(r.get('phase')=='review' for r in team.world['regions']) else 'partial'
team.world['metrics']=compile_world(team.world,team.out/'planet.json')
team.progress();atomic_json(team.out/'metrics.json',team.world['metrics'])
atomic_json(a.publish,json.loads((team.out/'planet.json').read_text()))
print(json.dumps(team.world['metrics'],indent=2))
