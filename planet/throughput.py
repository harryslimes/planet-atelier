#!/usr/bin/env python3
"""Measure streaming latency, aggregate throughput and server decode throughput.
Preserves eight 64k slots, vision and plain decoding; restores on failure.
"""
import argparse, concurrent.futures, copy, json, statistics, threading, time, urllib.request
from pathlib import Path
from experiment import ROOT, snapshot, current_argv, start, stop, telemetry
from world import atomic_json


def wave(case, bodies, log):
    case.mkdir(parents=True)
    offset=log.stat().st_size if log.exists() else 0
    barrier=threading.Barrier(len(bodies)+1)
    def call(item):
        lane,body=item
        body=copy.deepcopy(body);body['stream']=True;body['stream_options']={'include_usage':True}
        atomic_json(case/f'lane-{lane}-request.json',body)
        barrier.wait();t=time.monotonic();result={'lane':lane};parts=[];first=None
        try:
            req=urllib.request.Request('http://127.0.0.1:8080/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=300) as r:
                for line in r:
                    if not line.startswith(b'data:'):continue
                    data=line[5:].strip()
                    if data==b'[DONE]':break
                    event=json.loads(data)
                    if event.get('usage'):result['usage']=event['usage']
                    for choice in event.get('choices',[]):
                        text=choice.get('delta',{}).get('content','') or ''
                        if text:
                            if first is None:first=time.monotonic()
                            parts.append(text)
                        if choice.get('finish_reason'):result['finish_reason']=choice['finish_reason']
            result['seconds']=time.monotonic()-t
            result['ttft_seconds']=None if first is None else first-t
            result['text']=''.join(parts)
            n=result.get('usage',{}).get('completion_tokens',0)
            result['output_tokens_per_second']=n/result['seconds']
            result['post_first_token_tps']=(n-1)/(result['seconds']-result['ttft_seconds']) if first and n>1 else None
            receipt,_=json.JSONDecoder().raw_decode(result['text'].strip())
            expected=json.loads((ROOT/f'results/planet/plain-active8/nvfp4-65536/lane-{lane}-result.json').read_text())['expected']
            result['markers_correct']=sum(receipt.get(k)==v for k,v in expected.items())
        except Exception as e:result['error']=str(e)
        atomic_json(case/f'lane-{lane}-result.json',result);return result
    event=threading.Event();thread=threading.Thread(target=telemetry,args=(case/'gpu.jsonl',event));thread.start()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(bodies)) as pool:
            futures=[pool.submit(call,item) for item in enumerate(bodies)]
            t=time.monotonic();barrier.wait();rows=[f.result() for f in futures];seconds=time.monotonic()-t
    finally:event.set();thread.join(timeout=7)
    # Give the periodic server counter a chance to flush the final partial interval.
    time.sleep(1.1)
    with log.open() as f:f.seek(offset);events=[json.loads(l) for l in f if l.strip()]
    atomic_json(case/'server-events.json',events)
    intervals=[e for e in events if e.get('event')=='throughput']
    pure=[e for e in intervals if e['tokens']['computed_prefill']==0 and e['decode_batch']['average_size']==len(bodies) and e['interval_seconds']>=.8]
    generated=sum(r.get('usage',{}).get('completion_tokens',0) for r in rows)
    prompt=sum(r.get('usage',{}).get('prompt_tokens',0) for r in rows)
    times=[r['ttft_seconds'] for r in rows if r.get('ttft_seconds') is not None]
    rates=[r['post_first_token_tps'] for r in rows if r.get('post_first_token_tps') is not None]
    gpu=[json.loads(l) for l in (case/'gpu.jsonl').read_text().splitlines()]
    pure_seconds=sum(e['interval_seconds'] for e in pure)
    result={'concurrency':len(bodies),'seconds':seconds,'output_tokens':generated,'input_tokens':prompt,
        'aggregate_output_tps':generated/seconds,'ttft_median_seconds':statistics.median(times) if times else None,
        'ttft_max_seconds':max(times,default=None),'per_agent_post_first_token_tps_median':statistics.median(rates) if rates else None,
        'steady_full_batch_decode_tps':sum(e['tokens']['committed_decode'] for e in pure)/pure_seconds if pure_seconds else None,
        'steady_full_batch_sample_seconds':pure_seconds,'max_running':max((e['scheduler']['running'] for e in intervals),default=0),
        'completed':sum('error' not in r and bool(r.get('usage')) for r in rows),
        'retrieval_passed':sum(r.get('markers_correct')==3 for r in rows),
        'output_cap_reached':sum(r.get('usage',{}).get('completion_tokens')==bodies[r['lane']]['max_tokens'] for r in rows),
        'successful':sum('error' not in r and r.get('usage',{}).get('completion_tokens')==bodies[r['lane']]['max_tokens'] and r.get('markers_correct')==3 for r in rows),
        'peak_vram_mib':max((float(e['sample'].split(',')[0]) for e in gpu if e.get('sample')),default=None)}
    spec=[e['speculative'] for e in events if e.get('event')=='request_done' and e.get('speculative')]
    drafted=sum(e.get('drafted_tokens',0) for e in spec);accepted=sum(e.get('accepted_tokens',0) for e in spec)
    result['draft_acceptance']=accepted/drafted if drafted else None
    result['drafted_tokens']=drafted;result['accepted_draft_tokens']=accepted
    atomic_json(case/'result.json',result);print(case.name,json.dumps(result),flush=True);return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args()
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    saved=snapshot()
    if '--spec' in saved['argv']:raise RuntimeError('This plain-decoding probe requires a plain server; use mtp_throughput.py for MTP')
    atomic_json(out/'original-service.json',saved);allowed=[saved['argv']];results=[];keep=False
    bodies=[json.loads((ROOT/f'results/planet/plain-active8/nvfp4-65536/lane-{i}-request.json').read_text()) for i in range(8)]
    short=copy.deepcopy(bodies)
    # Keep all three audit records, image and design instruction; remove background only.
    for body in short:
        content=body['messages'][1]['content'][0]['text']
        selected=[]
        for label in ['EARLY','MIDDLE','LATE']:
            begin=content.index('### TARGET_'+label)
            end=content.find('### ',begin+4)
            selected.append(content[begin:end if end!=-1 else len(content)])
        selected.append(content[content.index('Start with one compact'):])
        body['messages'][1]['content'][0]['text']='\n'.join(selected)
    def run(chunk,label,items):
        row=wave(out/f'chunk{chunk}-{label}',items,Path(current_argv()[current_argv().index('--request-log-jsonl')+1]))
        row.update(prefill_chunk=chunk,workload=label);results.append(row);atomic_json(out/'results.json',results);return row
    try:
        for c in [1,4,8]:run(1024,f'short-c{c}',short[:c])
        for repeat in range(2):run(1024,f'long-r{repeat}',bodies)
        stop(allowed)
        tuned=list(saved['argv']);tuned[tuned.index('--prefill-chunk')+1]='4096';tuned[tuned.index('--request-log-jsonl')+1]=str(out/'tuned-server-requests.jsonl');allowed.append(tuned)
        try:
            start(saved,tuned,out/'tuned-server.log')
            for repeat in range(2):run(4096,f'long-r{repeat}',bodies)
            run(4096,'short-c8',short)
            baseline=[r for r in results if r['prefill_chunk']==1024 and r['workload'].startswith('long')]
            candidate=[r for r in results if r['prefill_chunk']==4096 and r['workload'].startswith('long')]
            improvement=statistics.mean(r['aggregate_output_tps'] for r in candidate)/statistics.mean(r['aggregate_output_tps'] for r in baseline)-1
            keep=improvement>.03 and all(r['successful']==8 and r['max_running']==8 for r in candidate)
            atomic_json(out/'selection.json',{'keep_tuned':keep,'long_workload_improvement_fraction':improvement,'criterion':'over 3% mean end-to-end gain, full output and marker checks, eight active requests'})
        except Exception as e:atomic_json(out/'tuning-failure.json',{'error':str(e)});print('TUNING FAILED',str(e),flush=True)
    finally:
        if not keep:
            stop(allowed);start(saved,saved['argv'],out/'restored-server.log')
        atomic_json(out/'final-service.json',{'argv':current_argv(),'tuned':keep,'matches_original':current_argv()==saved['argv']})

if __name__=='__main__':main()
