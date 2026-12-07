#!/usr/bin/env python3
"""Local tool-using agent team. Run with the project's NumPy-enabled Python."""
import argparse
import concurrent.futures
import copy
import json
import queue
import threading
import time
import urllib.request
from pathlib import Path
from browser import Browser
from world import BIOMES, KINDS, atomic_json, compile_world, make_world, validate_edit, coordination_metrics, connection_hints, supported_references

FEATURE = {'type':'object','properties':{
    'name':{'type':'string'},'kind':{'type':'string','enum':KINDS},
    'biome':{'type':'string','enum':BIOMES},
    **{k:{'type':'number'} for k in ['u','v','width','height']}},
    'required':['name','kind','biome','u','v','width','height']}
TOOLS = [{'type':'function','function':{'name':'commit_region',
    'description':'Replace your own region terrain recipes. Smooth features extend across borders. References cite neighbors whose existing features you continued. Returns validation feedback.',
    'parameters':{'type':'object','properties':{
        'features':{'type':'array','items':FEATURE},
        'references':{'type':'array','items':{'type':'integer'}},'note':{'type':'string'}},
        'required':['features','references','note']}}},
    {'type':'function','function':{'name':'inspect_neighbors','description':'Read adjacent region recipes from the phase snapshot.',
        'parameters':{'type':'object','properties':{}}}}]
TOOLS.append({'type':'function','function':{'name':'inspect_planet',
    'description':'Open the real WebGL planet in a browser, orbit toward your region and return a 448x448 screenshot. Required before committing visual review. The screenshot center is your region; assess terrain shape, biome continuity and neighboring features.',
    'parameters':{'type':'object','properties':{}}}})

SYSTEM = '''You are a terrain artist collaborating on a voxel planet using tools.
Build distinctive coherent terrain, sharing mountain chains and biomes across borders.
Adapt each region to its world position and latitude; avoid copying identical feature
positions/names across regions. Use unique local names. Neighbor coordinates are global
unit vectors: actually place features near the common border to make connections.
Use commit_region to publish 2 or 3 terrain features. u,v are fractions 0..1 within YOUR
region; width is angular radius 0.08..0.65 radians; height is -5..7 voxels at world radius
40. kind: mountain, basin (height <=0), plateau, crater. biome: forest, grassland, desert,
tundra, volcanic, wetland. Each feature needs a short evocative name.
In review, connection_hints give valid local positions/widths to overlap a neighbor.
Use at least one hint, keep its biome and cite its neighbor. Keep other local features.
Features have smooth global support and can cross borders. Your region's center and
neighbors define its location. In review, read neighbors and revise your features to
continue at least one neighbor's terrain or biome. Cite that neighbor ID in references
and explain the connection in note. Do not invent published neighbors. Never edit others.
Keep the note under 500 characters; it is durable memory for your next assignment.
During build, call commit_region. During visual review, first call inspect_planet,
look at the screenshot, then commit improvements. Mention one concrete visible detail
in your note. Do not claim visual inspection without the image. A successful commit
completes the assignment; no prose needed.'''


def compact_region(r):
    return dict(id=r['id'],face=r['face'],i=r['i'],j=r['j'],
                center=[round(x,3) for x in r['center']],neighbors=r['neighbors'],
                features=[{k:([round(x,3) for x in v] if k=='center' else v)
                           for k,v in f.items() if k not in ('u','v')} for f in r['features']],
                note=r['note'][:220])


class BudgetExhausted(RuntimeError):
    pass


class Budget:
    def __init__(self, total, seconds):
        self.remaining=total; self.deadline=time.monotonic()+seconds; self.lock=threading.Lock()
    def refund(self, amount):
        with self.lock:self.remaining+=max(0,amount)
    def reserve(self, amount):
        with self.lock:
            if time.monotonic()>=self.deadline or self.remaining<amount:
                return False
            self.remaining-=amount
            return True


class Team:
    system=SYSTEM
    require_connections=True
    def __init__(self,args):
        self.args=args; self.out=Path(args.output); self.out.mkdir(parents=True,exist_ok=False)
        self.world=make_world(args.seed,args.subdivisions,args.radius)
        self.lock=threading.RLock(); self.budget=Budget(args.budget,args.seconds)
        self.started=time.monotonic(); self.records=[]; self.events=[]; self.summaries={}
        self.active=0; self.peak_active=0; self.browser=None
        atomic_json(self.out/'config.json',vars(args))
    def event(self,**event):
        with self.lock:
            event={'elapsed':round(time.monotonic()-self.started,3),**event}
            self.events.append(event)
            with (self.out/'events.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
    def request(self,messages,max_tokens,tag,tools=None,thinking=None):
        if not self.budget.reserve(max_tokens):
            raise BudgetExhausted('run budget/deadline exhausted')
        body={'model':self.args.model,'messages':copy.deepcopy(messages),'temperature':0,
              'max_tokens':max_tokens,'enable_thinking':getattr(self.args,'thinking',False) if thinking is None else thinking,'seed':self.args.seed,
              'presence_penalty':0,'frequency_penalty':0}
        if tools: body['tools']=tools
        start=time.monotonic()
        with self.lock:
            index=len(self.records); record={'id':index,'tag':tag,'start':start-self.started,'request':body}
            self.records.append(record); self.active+=1; self.peak_active=max(self.peak_active,self.active)
            self.event(type='request_started',request_id=index,tag=tag)
        try:
            req=urllib.request.Request(self.args.endpoint+'/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=min(self.args.request_timeout,max(.1,self.budget.deadline-time.monotonic()))) as response:
                result=json.load(response)
            record['response']=result
            return result['choices'][0]['message']
        except Exception as e:
            record['error']=str(e)
            raise
        finally:
            with self.lock:
                record['seconds']=time.monotonic()-start; self.active-=1
                usage=record.get('response',{}).get('usage',{})
                if 'completion_tokens' in usage:self.budget.refund(max_tokens-usage['completion_tokens'])
                self.event(type='request_finished',request_id=index,tag=tag,seconds=record['seconds'],completion_tokens=usage.get('completion_tokens',0),prompt_tokens=usage.get('prompt_tokens',0),error=record.get('error'))
                atomic_json(self.out/f'request-{index:04d}.json',record)
    def progress(self):
        atomic_json(self.out/'world.json',self.world)
        if self.args.publish:
            atomic_json(Path(self.args.publish).parent/'progress.json',dict(
                title=self.world['title'],status=self.world['status'],
                built=sum(bool(r['features']) for r in self.world['regions']),total=len(self.world['regions']),
                requests=len(self.records),workers=self.args.workers,elapsed=time.monotonic()-self.started))
    def work(self,worker,tasks,snapshot,phase):
        while True:
            try:rid=tasks.get_nowait()
            except queue.Empty:return
            region=snapshot['regions'][rid]
            context={'brief':self.world['brief'],'region':compact_region(region),'phase':phase,
                     'neighbors':[compact_region(snapshot['regions'][k]) for k in region['neighbors']],
                     'instruction':'Build: references must be empty because neighbors are not published yet.' if phase=='build' else 'Review: inspect the planet screenshot, then connect to a published neighbor.'}
            if hasattr(self,'context_for'):context.update(self.context_for(snapshot,rid,phase))
            if phase=='review':context['connection_hints']=connection_hints(snapshot,rid)
            if self.args.lifetime=='summary':context['prior_worker_note']=self.summaries.get(worker,'')
            messages=[{'role':'system','content':self.system},{'role':'user','content':json.dumps(context)}]
            self.event(type='assigned',worker=worker,region=rid,phase=phase)
            done=False; seen=False; image_url=None
            for turn in range(self.args.turns):
                try:
                    tool_name='inspect_planet' if self.args.visual and phase=='review' and not seen else 'commit_region'
                    active_tools=[t for t in TOOLS if t['function']['name']==tool_name]
                    message=self.request(messages,self.args.tokens,dict(worker=worker,region=rid,phase=phase,turn=turn),active_tools)
                    calls=message.get('tool_calls') or []
                    messages.append({k:v for k,v in message.items() if k in ('role','content','tool_calls')})
                    if not calls:
                        messages=messages[:2]
                        messages.append({'role':'user','content':'No edit was applied. Use the task tools; inspect_planet first in visual review, then commit_region.'})
                        self.event(type='invalid',worker=worker,region=rid,phase=phase,error='no tool call')
                        continue
                    for call in calls:
                        try:
                            name=call['function']['name']; data=json.loads(call['function']['arguments'])
                            if name!=tool_name:raise ValueError('Current step requires '+tool_name)
                            if name=='inspect_planet':
                                if not self.args.visual or phase!='review':raise ValueError('browser inspection is available in visual review after the build snapshot exists')
                                image_url=self.browser.inspect(getattr(self,'review_scene',self.out/'review-scene.json'),region['center'],getattr(self,'image_dir',self.out)/f'region-{rid:03d}.png')
                                feedback={'image':'Screenshot follows. Center is your region; neighboring terrain is visible around it.'}
                                self.event(type='browser_inspection',worker=worker,region=rid,phase=phase,path=f'region-{rid:03d}.png')
                            elif name=='inspect_neighbors':
                                feedback=context['neighbors']
                            elif name=='commit_region':
                                if self.args.visual and phase=='review' and not seen:raise ValueError('Call inspect_planet and examine the screenshot before committing review')
                                edit=validate_edit(self.world,rid,data,snapshot)
                                if self.require_connections and phase=='review' and any(r['features'] for r in context['neighbors']) and not edit['references']:
                                    raise ValueError('review must reference at least one published adjacent region')
                                if self.require_connections and phase=='review' and context.get('connection_hints') and not supported_references(snapshot,rid,edit):
                                    raise ValueError('No cited feature physically connects. Use one connection_hint u,v,width,biome and cite its neighbor.')
                                with self.lock:
                                    self.world['regions'][rid].update(edit,worker=worker,phase=phase)
                                    self.summaries[worker]=edit['note']
                                    self.progress()
                                feedback={'accepted':True}; done=True
                                self.event(type='commit',worker=worker,region=rid,phase=phase,edit=edit)
                            else:raise ValueError('unknown tool')
                        except (ValueError,TypeError,KeyError) as e:
                            feedback={'error':str(e)}
                            self.event(type='invalid',worker=worker,region=rid,phase=phase,error=str(e))
                        messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(feedback)})
                    if done:break
                    # Rebuild a small working context instead of replaying tool history.
                    content=[{'type':'text','text':json.dumps(context)+'\nLatest tool result: '+json.dumps(feedback)}]
                    if image_url:
                        content.append({'type':'image_url','image_url':{'url':image_url}})
                        seen=True
                        content[0]['text']+='\nYou now have the browser screenshot. Examine it and call commit_region.'
                    messages=[{'role':'system','content':self.system},{'role':'user','content':content}]
                except BudgetExhausted as e:
                    self.event(type='limit_stop',worker=worker,region=rid,phase=phase,error=str(e))
                    break
                except Exception as e:
                    self.event(type='request_error',worker=worker,region=rid,phase=phase,error=str(e))
                    break
            if not done:self.event(type='unfinished',worker=worker,region=rid,phase=phase)
            tasks.task_done()
    def run(self):
        self.world['status']='planning'; self.progress()
        try:
            message=self.request([{'role':'user','content':
                'Design a solid rocky spherical voxel planet with oceans, mountains, plateaus, basins and craters. No floating islands, trees, buildings, caves, bridges, hollow core or custom materials: those are unsupported. Use ordinary forest/grassland/desert/tundra/volcanic/wetland ground colors. Give geographic variation by latitude and hemisphere. Reply only JSON with title (under 60 characters) and brief (under 1000 characters). Describe a connected global geography, climate and 3 memorable terrain motifs. No markdown.'}],384,{'phase':'plan'})
            content=message.get('content','').strip()
            if content.startswith('```'):content=content.split('\n',1)[1].rsplit('```',1)[0]
            brief=json.loads(content)
            if not isinstance(brief.get('title'),str) or not isinstance(brief.get('brief'),str):raise ValueError('invalid brief')
            self.world.update(title=brief['title'][:60],brief=brief['brief'][:1000])
        except Exception as e:
            self.event(type='planning_failed',error=str(e))
        for phase in ['build','review'] if self.args.review else ['build']:
            self.world['status']=phase; self.progress()
            snapshot=copy.deepcopy(self.world); atomic_json(self.out/f'before-{phase}.json',snapshot)
            if phase=='review':
                self.before_review=coordination_metrics(snapshot)
                if self.args.visual:
                    compile_world(snapshot,self.out/'review-scene.json')
                    self.browser=Browser(self.args.browser_url)
            tasks=queue.Queue()
            for region in self.world['regions']:tasks.put(region['id'])
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.args.workers) as pool:
                futures=[pool.submit(self.work,w,tasks,snapshot,phase) for w in range(self.args.workers)]
                for f in futures:f.result()
            if self.browser:self.browser.close();self.browser=None
        return self.finish()

    def finish(self):
        elapsed=time.monotonic()-self.started
        usage=[r.get('response',{}).get('usage',{}) for r in self.records]
        tokens=sum(u.get('completion_tokens',0) for u in usage)
        commits=[e for e in self.events if e['type']=='commit']
        self.world['metrics']=dict(seconds=elapsed,workers=self.args.workers,lifetime=self.args.lifetime,
            requests=len(self.records),completion_tokens=tokens,prompt_tokens=sum(u.get('prompt_tokens',0) for u in usage),
            max_prompt_tokens=max((u.get('prompt_tokens',0) for u in usage),default=0),
            mean_prompt_tokens=sum(u.get('prompt_tokens',0) for u in usage)/max(1,len(usage)),
            output_tokens_per_second=tokens/elapsed,peak_client_requests=self.peak_active,
            reserved_output_tokens=self.args.budget-self.budget.remaining,
            browser_inspections=sum(e['type']=='browser_inspection' for e in self.events),
            invalid_edits=sum(e['type']=='invalid' for e in self.events),
            request_errors=sum(e['type']=='request_error' for e in self.events),
            limit_stops=sum(e['type']=='limit_stop' for e in self.events),
            review_commits=sum(e['phase']=='review' for e in commits),
            commits_per_worker={str(w):sum(e['worker']==w for e in commits) for w in range(self.args.workers)},
            valid_regions_per_second=sum(bool(r['features']) for r in self.world['regions'])/elapsed,
            source='local-model',before_review=getattr(self,'before_review',None),after_review=coordination_metrics(self.world))
        prior=self.world.get('prior_run_metrics')
        if prior:
            m=self.world['metrics'];m['continuation_only']={k:m[k] for k in ['seconds','requests','completion_tokens','prompt_tokens']}
            for key in ['seconds','requests','completion_tokens','prompt_tokens','reserved_output_tokens','browser_inspections','invalid_edits','request_errors','limit_stops','review_commits']:
                m[key]+=prior.get(key,0)
            m['max_prompt_tokens']=max(m['max_prompt_tokens'],prior.get('max_prompt_tokens',0))
            m['peak_client_requests']=max(m['peak_client_requests'],prior.get('peak_client_requests',0))
            m['mean_prompt_tokens']=m['prompt_tokens']/max(1,m['requests'])
            m['output_tokens_per_second']=m['completion_tokens']/m['seconds']
            m['valid_regions_per_second']=sum(bool(r['features']) for r in self.world['regions'])/m['seconds']
            for worker,value in prior.get('commits_per_worker',{}).items():m['commits_per_worker'][worker]=m['commits_per_worker'].get(worker,0)+value
        self.world['status']='complete' if all(r['features'] and (not self.args.review or r.get('phase')=='review') for r in self.world['regions']) else 'partial'
        self.world['metrics']=compile_world(self.world,self.out/'planet.json')
        self.progress(); atomic_json(self.out/'metrics.json',self.world['metrics'])
        if self.args.publish and (not self.world.get('geography') or self.world['metrics']['geography']['passed'] and self.world['status']=='complete' and self.world.get('global_review',{}).get('approved') is True):
            atomic_json(self.args.publish,json.loads((self.out/'planet.json').read_text()))
        print(json.dumps(self.world['metrics'],indent=2),flush=True)
        return self.world['metrics']


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True); p.add_argument('--publish')
    p.add_argument('--endpoint',default='http://127.0.0.1:8080');p.add_argument('--model',default='qwen3.8-27b-swift')
    p.add_argument('--workers',type=int,default=4);p.add_argument('--subdivisions',type=int,default=2)
    p.add_argument('--radius',type=int,default=40);p.add_argument('--seed',type=int,default=17)
    p.add_argument('--tokens',type=int,default=650);p.add_argument('--turns',type=int,default=4)
    p.add_argument('--budget',type=int,default=200000);p.add_argument('--seconds',type=float,default=1200)
    p.add_argument('--request-timeout',type=float,default=180)
    p.add_argument('--lifetime',choices=['fresh','summary'],default='fresh')
    p.add_argument('--review',action=argparse.BooleanOptionalAction,default=True)
    p.add_argument('--visual',action=argparse.BooleanOptionalAction,default=True)
    p.add_argument('--browser-url',default='http://127.0.0.1:8095')
    p.add_argument('--demo',action='store_true')
    return p


def main():
    args=parser().parse_args()
    if not (1<=args.workers<=64 and 1<=args.subdivisions<=6 and 12<=args.radius<=80 and 64<=args.tokens<=2048 and 1<=args.turns<=6 and args.budget>=384 and args.seconds>0):
        raise SystemExit('Invalid scale: workers 1..64, subdivisions 1..6, radius 12..80, tokens 64..2048, turns 1..6, budget >=384, seconds >0')
    if args.demo:
        world=make_world(args.seed,args.subdivisions,args.radius);world.update(title='Atelier / sample world',status='demo')
        for r in world['regions']:
            edit={'features':[dict(name='Sample ridge',kind='mountain',biome=BIOMES[r['id']%6],u=.5,v=.5,width=.35,height=4)],'note':'Offline fixture, not agent output','references':[]}
            r.update(validate_edit(world,r['id'],edit,world))
        world['metrics']={'source':'offline-demo','workers':0}
        out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
        compile_world(world,out/'planet.json')
        if args.publish:atomic_json(args.publish,json.loads((out/'planet.json').read_text()))
    else:Team(args).run()

if __name__=='__main__':main()
