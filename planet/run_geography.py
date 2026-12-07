#!/usr/bin/env python3
"""Shared agent-authored continents, bounded local work and measured global repair."""
import concurrent.futures
import copy
import json
import queue
from pathlib import Path
from run import Team,parser
from browser import Browser
from world import atomic_json,compile_world,coordination_metrics
from geography import validate_plan,measurements,assignment

SYSTEM='''You are a terrain artist in a collaborative voxel planet team. A shared geometric
map already defines three continents and 60-70% ocean. Respect your assignment's land/ocean
samples: ocean regions develop seabed basins and low ridges; continental regions develop
lowlands, distinct localized mountains and biome transitions. Coastlines are fixed.
Local features are blended, not stacked. Do not try to raise ocean assignments into land.
Use commit_region to publish 1..3 features, each with name, kind, biome, u,v,width,height.
u,v are 0..1 in your region, width .08.. .65 radians, height -5..7 at radius 40. Kinds:
mountain, basin (nonpositive height), plateau, crater. Biomes: forest,grassland,desert,tundra,
volcanic,wetland. Prefer gentle heights -2..3; use a narrow 5..7 ridge only where appropriate.
Use latitude climate: green tropics, some dry middle latitudes, tundra toward poles.
Each feature's center can be located using the assignment's sample coordinates.
Honor each named continent's character biome in your assignment. Keep most continental land green or sandy, not rock/snow. Blue/cyan is ocean; gray is
rock and white is snow. Never describe gray or white as water.
During build, references are empty. During review, call inspect_planet first, examine
its image and measurement feedback, then commit improvements. Keep features that already
work. Connection hints are optional: cite a neighbor only if you continue its actual
terrain/biome; do not add uplifts just to make a connection. Ocean boundaries also connect.
Prioritize shared geography and repair instructions over extra landmarks. In a note under
500 characters, state your land/ocean role and one actual visible detail during review.
A successful tool commit completes your assignment. No prose outside tools.'''

PLAN_PROMPT='''Design an agent-authored geographic map for a spherical voxel planet. Return JSON only:
{"title":"...","brief":"...","continents":[{"name":"...","longitude":0,"latitude":15,"width":0.70,"stretch":0.12,"rotation":20,"character":"forest"}, ...]}.
Exactly THREE continents, centers in degrees, longitude -180..180 and latitude -55..55.
Place their longitudes roughly 120 degrees apart to keep distinct oceans between them.
Width is angular radius in radians .55.. .85; widths around .67.. .71 give roughly 65%
ocean in total. Stretch -.2.. .2 creates elliptical coasts; rotation -180..180 turns them.
Use distinct widths, gentle stretches, latitude offsets and names. character is one of
forest,grassland,desert,tundra,volcanic,wetland. Title <=60 characters. Write a useful geographic brief; there is no character limit.
The renderer gives mildly irregular coasts, oceans, climate bands, mountains and polar land
snow. No buildings, trees, rivers, floating islands, caves or unsupported promises.
Aim for 60-70% ocean area, three disconnected major continents, mostly green/sandy land,
localized mountains and little snow outside polar regions. Describe those actual goals.
This JSON is the geometric source of truth; regional agents will build inside it.'''


def parse_json(message):
    text=message.get('content','').strip()
    if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0]
    return json.loads(text)


class GeographyTeam(Team):
    system=SYSTEM
    require_connections=False
    def context_for(self,snapshot,rid,phase):
        return {'assignment':assignment(snapshot,snapshot['regions'][rid]),
                'global_measurements':getattr(self,'latest_measurements',{}),
                'repair_instruction':getattr(self,'repairs',{}).get(rid,''),
                'instruction':'Respect the shared geography. During review inspect the image, verify water/land colors and improve local terrain; neighbor connections are optional.'}
    def plan(self):
        feedback=''
        for attempt in range(5):
            msg=self.request([{'role':'user','content':PLAN_PROMPT+'\nDistinct design request: '+getattr(self.args,'design','A balanced ocean world with varied landforms.')+'\nVariation seed '+str(self.args.seed)+'. Use a longitude rotation of '+str((self.args.seed*47)%360-180)+' degrees from the example layout, wrapping longitudes into -180..180. Vary centers and widths; do not copy the example names.'+feedback}],getattr(self.args,'plan_tokens',4096),{'phase':'geography-plan','attempt':attempt})
            try:
                plan=validate_plan(parse_json(msg))
                self.world.update(version=2,title=plan.pop('title'),brief=plan.pop('brief'),geography=plan)
                m=measurements(self.world);atomic_json(self.out/f'plan-{attempt}.json',{'plan':self.world['geography'],'measurements':m})
                if not m['passed']:raise ValueError(json.dumps(m))
                self.latest_measurements=m;self.event(type='geography_plan_accepted',attempt=attempt,measurements=m);return
            except (ValueError,TypeError,KeyError) as e:
                feedback='\nYour previous proposal was rejected. Correct it using this measured feedback: '+str(e)
                self.event(type='geography_plan_rejected',attempt=attempt,error=str(e))
        raise RuntimeError('No valid global geography after five attempts; refusing to invent a fallback map')
    def phase(self,phase,label,ids=None):
        self.world['status']=label;self.progress();snapshot=copy.deepcopy(self.world)
        atomic_json(self.out/f'before-{label}.json',snapshot)
        self.latest_measurements=measurements(snapshot)
        self.image_dir=self.out/label;self.image_dir.mkdir(exist_ok=True)
        if phase=='review':
            self.review_scene=self.image_dir/'scene.json';compile_world(snapshot,self.review_scene)
            self.browser=Browser(self.args.browser_url)
        tasks=queue.Queue()
        for rid in (range(len(self.world['regions'])) if ids is None else ids):tasks.put(rid)
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.args.workers) as pool:
                futures=[pool.submit(self.work,w,tasks,snapshot,phase) for w in range(self.args.workers)]
                for f in futures:f.result()
        finally:
            if self.browser:self.browser.close();self.browser=None
        atomic_json(self.out/f'after-{label}.json',self.world)
    def global_review(self,iteration):
        directory=self.out/f'global-{iteration}';directory.mkdir();scene=directory/'planet.json'
        metric=compile_world(self.world,scene)['geography'];self.latest_measurements=metric
        content=[{'type':'text','text':json.dumps({'brief':self.world['brief'],'map':self.world['geography'],
            'measured_geography':metric,'regions':[{'id':r['id'],'role':assignment(self.world,r)['role'],'center':[round(v,3) for v in r['center']]} for r in self.world['regions']]})+
            '\nYou are an acceptance inspector, not a critic asked to find improvements. Accept a result that satisfies the brief, even if further artistic improvements are possible. Inspect these THREE whole-planet views, centered on each named continent. Blue/cyan is ocean, gray is rock, white is snow. Check the brief against images AND measurements. Return JSON only: {"approved":true or false,"observations":["concrete visible facts"],"repairs":[{"region":integer,"instruction":"specific terrain correction"}]}. Approve only if all numerical checks pass and the geography visually matches. The brief explicitly permits localized mountains and mixed biomes. Small gray rock patches and isolated snow peaks are valid terrain, not a reason to reject a green/desert continent. Judge the overall geographic balance; do not demand uniform color or zero rock. Measurements quantify coverage more reliably than perspective images. A forest/grassland continent is allowed to have a gray mountain patch in its center. Removing such patches for uniform biome color would contradict the requested localized mountains. Do not reject a passing world for that reason. Reject only a substantial mismatch with the global brief (missing oceans/continents, excessive rock/snow, wrong overall biome character, broken geometry). Request up to 8 targeted repairs if needed; no unsupported features. Do not invent defects just to fill repairs. If approved, repairs must be empty.'}]
        browser=Browser(self.args.browser_url)
        try:
            for i,c in enumerate(self.world['geography']['continents']):
                image=browser.inspect(scene,c['center'],directory/f'continent-{i}.png',overview=True)
                content.append({'type':'image_url','image_url':{'url':image}})
                self.event(type='global_browser_inspection',iteration=iteration,continent=c['name'])
        finally:browser.close()
        review=parse_json(self.request([{'role':'user','content':content}],1400,{'phase':'global-review','iteration':iteration}))
        if type(review.get('approved')) is not bool or not isinstance(review.get('repairs'),list) or not isinstance(review.get('observations'),list):raise ValueError('invalid global review JSON')
        if len(review['repairs'])>8:raise ValueError('global review requested more than eight repairs')
        for r in review['repairs']:
            if type(r.get('region')) is not int or not 0<=r['region']<len(self.world['regions']) or not isinstance(r.get('instruction'),str):raise ValueError('invalid repair assignment')
        review['approved']=review['approved'] and metric['passed'] and not review['repairs']
        review['measurements']=metric;atomic_json(directory/'review.json',review)
        self.world['global_review']=review;self.event(type='global_review',iteration=iteration,approved=review['approved'])
        return review
    def run(self):
        if getattr(self.args,'resume',None):
            self.world=json.loads(Path(self.args.resume).read_text())
            self.world.pop('voxels',None)
            self.world['continuation_of']=str(Path(self.args.resume).resolve())
            self.world['prior_run_metrics']=copy.deepcopy(self.world['metrics'])
            self.world['metrics']={}
            self.before_review=coordination_metrics(self.world)
            self.world['status']='review';self.progress()
        else:
            self.world['status']='planning';self.progress();self.plan();self.progress()
            self.phase('build','build');self.before_review=coordination_metrics(self.world)
            self.phase('review','review')
        for iteration in range(3):
            review=self.global_review(iteration)
            if review['approved']:break
            if iteration==2:break
            self.repairs={r['region']:r['instruction'] for r in review['repairs']}
            if not self.repairs:
                # Numerical failures still produce explicit geographic repair assignments.
                for region in self.world['regions']:
                    if assignment(self.world,region)['role']!='ocean':self.repairs[region['id']]='Reduce excessive highlands; use lowland heights 0..2 and small isolated ridges. Follow global metrics: '+json.dumps(review['measurements']['checks'])
            self.phase('review',f'repair-{iteration+1}',sorted(self.repairs))
        metrics=self.finish()
        if not self.world.get('global_review',{}).get('approved'):
            self.world['status']='needs-repair';self.progress()
            artifact=json.loads((self.out/'planet.json').read_text());artifact['status']='needs-repair';atomic_json(self.out/'planet.json',artifact)
            raise RuntimeError('Global acceptance failed; candidate saved but not published')
        return metrics


def main():
    cli=parser();cli.add_argument('--resume');cli.add_argument('--design',default='A balanced ocean world with varied landforms.');args=cli.parse_args()
    if not args.visual or not args.review:raise SystemExit('Geography benchmark requires browser review')
    GeographyTeam(args).run()

if __name__=='__main__':main()
