"""Measured run accounting; does not infer decode speed from non-streaming calls."""
import hashlib,json,statistics,subprocess,threading,time
from collections import Counter
from pathlib import Path
from world import atomic_json


def distribution(values):
    values=sorted(values)
    if not values:return {'count':0,'mean':None,'p50':None,'p95':None,'max':None}
    def pct(p):
        x=(len(values)-1)*p;i=int(x);return values[i]+(values[min(i+1,len(values)-1)]-values[i])*(x-i)
    return dict(count=len(values),mean=statistics.mean(values),p50=pct(.5),p95=pct(.95),max=values[-1])


def request_stats(records,wall):
    completed=[r for r in records if 'response' in r and 'error' not in r]
    usage=[r['response'].get('usage',{}) for r in completed]
    output=sum(u.get('completion_tokens',0) for u in usage)
    edges=[]
    for r in records:
        edges.extend([(r['start'],1),(r['start']+r.get('seconds',0),-1)])
    active=peak=0;last=busy=area=0.;hist={}
    for t,delta in sorted(edges):
        dt=max(0,t-last)
        if active:busy+=dt;area+=active*dt
        hist[active]=hist.get(active,0)+dt
        active+=delta;peak=max(peak,active);last=t
    hist[0]=hist.get(0,0)+max(0,wall-last)
    return dict(attempts=len(records),successful=len(completed),errors=sum('error' in r for r in records),
        completion_tokens=output,prompt_tokens=sum(u.get('prompt_tokens',0) for u in usage),
        output_tokens_per_wall_second=output/wall if wall else 0,
        output_tokens_per_request_active_second=output/busy if busy else 0,
        request_active_seconds=busy,mean_inflight_over_wall=area/wall if wall else 0,peak_inflight=peak,
        seconds_by_inflight={str(k):v for k,v in sorted(hist.items())},
        successful_latency_seconds=distribution([r['seconds'] for r in completed]),
        failed_latency_seconds=distribution([r['seconds'] for r in records if 'error' in r]),
        prompt_length_tokens=distribution([u.get('prompt_tokens',0) for u in usage]),
        output_length_tokens=distribution([u.get('completion_tokens',0) for u in usage]),
        finish_reasons=dict(Counter(c.get('finish_reason','unknown') for r in completed for c in r['response'].get('choices',[]))))


class RunMonitor:
    def __init__(self,team):
        self.team=team;self.stop_event=threading.Event();self.samples=[];self.errors=[]
        self.started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
        root=Path(__file__).parent
        files=[*root.glob('*.py'),*root.glob('*.cjs'),*root.glob('web/*.js'),*root.glob('web/*.html'),*root.glob('web/*.css')]
        self.sources={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
        self.thread=threading.Thread(target=self.sample,daemon=True);self.thread.start()
    def sample(self):
        fields='index,name,memory.used,memory.total,utilization.gpu,utilization.memory,power.draw,temperature.gpu'
        while not self.stop_event.is_set():
            try:
                result=subprocess.run(['nvidia-smi','--query-gpu='+fields,'--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3,check=True)
                for line in result.stdout.splitlines():
                    parts=[p.strip() for p in line.split(',')]
                    row=dict(elapsed=time.monotonic()-self.team.started,index=parts[0],name=parts[1])
                    for key,value in zip(['memory_used_mib','memory_total_mib','gpu_util_percent','memory_util_percent','power_watts','temperature_c'],parts[2:]):
                        try:row[key]=float(value)
                        except ValueError:row[key]=None
                    self.samples.append(row)
                    with (self.team.out/'gpu-samples.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
            except Exception as e:
                if not self.errors:self.errors.append(str(e))
            self.stop_event.wait(1)
    def finish(self,error=None):
        wall=time.monotonic()-self.team.started;self.stop_event.set();self.thread.join(timeout=4)
        team=self.team;phases={}
        for name in sorted({r['tag'].get('phase','unknown') for r in team.records}):
            records=[dict(r) for r in team.records if r['tag'].get('phase','unknown')==name]
            start=min(r['start'] for r in records);end=max(r['start']+r.get('seconds',0) for r in records)
            for r in records:r['start']-=start
            phases[name]=dict(wall_span_seconds=end-start,**request_stats(records,end-start))
        devices={}
        for idx in sorted({s['index'] for s in self.samples}):
            rows=[s for s in self.samples if s['index']==idx]
            devices[idx]={'name':rows[0]['name'],'samples':len(rows)}
            for key in ['memory_used_mib','gpu_util_percent','memory_util_percent','power_watts','temperature_c']:
                devices[idx][key]=distribution([r[key] for r in rows if r[key] is not None])
        report=dict(schema_version=1,status='failed' if error else 'complete',error=error,started_utc=self.started_utc,
            wall_seconds=wall,model=team.args.model,seed=team.args.seed,configured_workers=team.args.workers,
            resumed_from=team.args.resume,scope='this invocation only; includes planning, building, browser reviews and compilation',
            requests=request_stats(team.records,wall),agents={str(w):request_stats([r for r in team.records if str(r['tag'].get('worker','coordinator'))==str(w)],wall) for w in [*range(team.args.workers),'coordinator']},phases=phases,gpu=dict(devices=devices,errors=self.errors,sample_interval_seconds=1),
            events=dict(Counter(e['type'] for e in team.events)),quality=team.world.get('metrics',{}).get('geography'),
            source_sha256=self.sources,config=vars(team.args),
            timing_limits='Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.',
            ttft_seconds=None,decode_tokens_per_second=None,speculative_acceptance=None)
        atomic_json(team.out/'performance.json',report)
        r=report['requests'];lat=r['successful_latency_seconds']
        lines=['# Run performance',f"Status: {report['status']}. Model: {team.args.model}. Seed: {team.args.seed}.",
            f"Wall time: {wall:.2f}s. Output: {r['completion_tokens']:,} tokens; input: {r['prompt_tokens']:,} tokens.",
            f"Aggregate output: **{r['output_tokens_per_wall_second']:.2f} tok/s end to end**, {r['output_tokens_per_request_active_second']:.2f} tok/s during HTTP-active intervals.",
            f"Requests: {r['attempts']} attempted, {r['successful']} successful, {r['errors']} failed. Peak concurrency: {r['peak_inflight']}; wall-weighted mean: {r['mean_inflight_over_wall']:.2f}.",
            f"Successful request latency (seconds): {json.dumps(lat)}.",'## Phases','| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |','|---|---:|---:|---:|---:|']
        for name,p in phases.items():lines.append(f"| {name} | {p['wall_span_seconds']:.2f} | {p['completion_tokens']} | {p['output_tokens_per_wall_second']:.2f} | {p['attempts']} |")
        lines+=['## GPU',json.dumps(devices,indent=2),'## Validation and review events',json.dumps(report['events'],indent=2),'## Measurement limits',report['timing_limits'],'Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.']
        (team.out/'PERFORMANCE.md').write_text('\n\n'.join(lines)+'\n')
        return report
