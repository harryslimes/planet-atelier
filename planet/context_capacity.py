#!/usr/bin/env python3
"""Eight simultaneous long-context requests, with vision resident and real image input."""
import argparse
import base64
import concurrent.futures
import json
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from experiment import ROOT, snapshot, config, start, stop, current_argv, telemetry
from world import atomic_json
sys.path.insert(0,str(ROOT/'bench'))
from long_context import document


def post(route,body):
    req=urllib.request.Request('http://127.0.0.1:8080'+route,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=300) as r:return json.load(r)


def wave(case,context,image_url):
    target=context-2048
    n=max(10,target//85)
    for _ in range(4):
        doc,_=document(n,190)
        count=post('/v1/messages/count_tokens',{'model':'qwen3.8-27b-swift','messages':[{'role':'user','content':doc}]})['input_tokens']
        if abs(count-target)<80:break
        n=max(10,int(n*target/count))
    barrier=threading.Barrier(8);started=time.monotonic()
    def request(lane):
        doc,expected=document(n,190+lane)
        instruction=('Start with one compact JSON line containing ONLY the exact audit_marker values for keys early, middle, late from TARGET_EARLY, TARGET_MIDDLE, TARGET_LATE. No markdown fences. '
            'Then write a long detailed 100-item numbered engineering design for a collaborative voxel planet agent system, addressing context management, ownership, browser visual inspection, biome continuity and caching. '
            'Use at least 1500 words after the JSON line, and discuss concrete details visible in the attached planet image. The record corpus is synthetic background for the retrieval check.')
        body={'model':'qwen3.8-27b-swift','messages':[
            {'role':'system','content':f'Capacity probe {case.name}, lane {lane}. Follow the retrieval format exactly.'},
            {'role':'user','content':[{'type':'text','text':doc+'\n'+instruction},{'type':'image_url','image_url':{'url':image_url}}]}],
            'max_tokens':1024,'temperature':0,'presence_penalty':0,'frequency_penalty':0,'enable_thinking':False,'seed':17}
        atomic_json(case/f'lane-{lane}-request.json',body)
        barrier.wait();t=time.monotonic();result={'lane':lane,'expected':expected}
        try:
            response=post('/v1/chat/completions',body);result['response']=response
            content=response['choices'][0]['message'].get('content','').strip()
            # First object is the explicitly requested retrieval receipt.
            receipt,_=json.JSONDecoder().raw_decode(content)
            result['markers_correct']=sum(receipt.get(k)==v for k,v in expected.items())
            result['pass']=result['markers_correct']==3
        except Exception as e:result.update({'error':str(e),'pass':False})
        result['seconds']=time.monotonic()-t;atomic_json(case/f'lane-{lane}-result.json',result)
        return result
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(request,range(8)))
    usage=[r.get('response',{}).get('usage',{}) for r in results]
    return dict(seconds=time.monotonic()-started,context_limit=context,shared_kv_capacity=context*8,
        completed=sum('response' in r for r in results),passed=sum(r.get('pass',False) for r in results),
        min_prompt_tokens=min(u.get('prompt_tokens',0) for u in usage),max_prompt_tokens=max(u.get('prompt_tokens',0) for u in usage),
        total_prompt_tokens=sum(u.get('prompt_tokens',0) for u in usage),completion_tokens=sum(u.get('completion_tokens',0) for u in usage))


def followup_wave(case):
    barrier=threading.Barrier(8);started=time.monotonic()
    def call(lane):
        body=json.loads((case/f'lane-{lane}-request.json').read_text())
        previous=json.loads((case/f'lane-{lane}-result.json').read_text())
        if 'response' not in previous:
            barrier.wait();return {'lane':lane,'error':'initial request failed'}
        body['messages'].append({'role':'assistant','content':previous['response']['choices'][0]['message']['content']})
        body['messages'].append({'role':'user','content':'Start with the compact JSON object with the same early, middle and late marker values from the original document. Then write 30 detailed numbered improvements to the agent design. No markdown fences.'})
        body['max_tokens']=512
        barrier.wait();t=time.monotonic()
        try:
            response=post('/v1/chat/completions',body)
            answer,_=json.JSONDecoder().raw_decode(response['choices'][0]['message']['content'].strip())
            passed=all(answer.get(k)==v for k,v in previous['expected'].items())
            result={'lane':lane,'response':response,'pass':passed,'seconds':time.monotonic()-t}
        except Exception as e:result={'lane':lane,'error':str(e),'pass':False}
        atomic_json(case/f'lane-{lane}-followup.json',result);return result
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:rows=list(pool.map(call,range(8)))
    return {'seconds':time.monotonic()-started,'passed':sum(r.get('pass',False) for r in rows),
            'cached_tokens':[r.get('response',{}).get('usage',{}).get('prompt_tokens_details',{}).get('cached_tokens',0) for r in rows]}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True)
    p.add_argument('--contexts',nargs='+',type=int,default=[32768,65536,57344,49152])
    p.add_argument('--dtypes',nargs='+',default=['nvfp4','int8'])
    p.add_argument('--profile',choices=['lean-plain'],default='lean-plain')
    p.add_argument('--host-checkpoints',type=int,default=0)
    p.add_argument('--device-checkpoints',type=int,default=0)
    p.add_argument('--endpoint-cache',action='store_true',help='Retain conversation endpoints, with no shared prefixes or long anchors')
    p.add_argument('--no-graphs',action='store_true')
    p.add_argument('--leave-best',action='store_true')
    p.add_argument('--showcase',action='store_true')
    p.add_argument('--wait-for-planet',type=Path)
    p.add_argument('--after',type=Path,help='Wait for a prior experiment restoration receipt before accessing the GPU')
    p.add_argument('--image',default=str(ROOT/'results/planet/visual-pilot-v3/region-000.png'))
    args=p.parse_args()
    if args.wait_for_planet:
        deadline=time.monotonic()+1800
        while not args.wait_for_planet.exists():
            if time.monotonic()>deadline:raise TimeoutError('Previous planet run did not finish')
            time.sleep(2)
    if args.after:
        deadline=time.monotonic()+1800
        while not args.after.exists():
            if time.monotonic()>deadline:raise TimeoutError('Previous experiment did not restore the service')
            time.sleep(2)
        if not json.loads(args.after.read_text()).get('matches_original'):raise RuntimeError('Prior service restoration did not match')
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    original=snapshot();atomic_json(out/'original-service.json',original);allowed=[original['argv']];rows=[];keep=False
    image_url='data:image/png;base64,'+base64.b64encode(Path(args.image).read_bytes()).decode()
    try:
        stop(allowed)
        for dtype in args.dtypes:
            for context in args.contexts:
                case=out/f'{dtype}-{context}';case.mkdir()
                argv=config(original,dtype,8,32768,case/'server-requests.jsonl')
                argv[argv.index('--max-context')+1]=str(context)
                argv[argv.index('--kv-capacity')+1]=str(context*8)
                # Root-only mode prevents optional long-prompt checkpoint captures from
                # consuming the eight state slots reserved for active agents.
                for flag in ['--device-state-slots','--host-state-slots','--host-kv-mib',
                             '--max-private-continuations','--max-shared-prefixes','--max-long-anchors-per-continuation']:
                    if flag in argv:
                        index=argv.index(flag);del argv[index:index+2]
                if '--no-prefix-reuse' in argv:argv.remove('--no-prefix-reuse')
                if args.endpoint_cache:
                    argv.extend(['--device-state-slots',str(args.device_checkpoints),'--host-state-slots',str(args.host_checkpoints),'--host-kv-mib','0',
                                 '--max-long-anchors-per-continuation','0','--max-shared-prefixes','0','--max-private-continuations','8'])
                else:argv.append('--no-prefix-reuse')
                if args.profile=='lean-plain':
                    argv[argv.index('--prefill-chunk')+1]='1024'
                    for flag in ['--spec','--draft-tokens']:
                        if flag in argv:
                            index=argv.index(flag);del argv[index:index+2]
                    if '--lm-head-draft' in argv:argv.remove('--lm-head-draft')
                if args.no_graphs:argv.append('--no-cuda-graph')
                argv.extend(['--log-stats-interval-ms','1000','--pending-timeout-ms','300000'])
                allowed.append(argv);atomic_json(case/'command.json',argv)
                try:
                    print(f'START {dtype}: 8 agents x {context} context, {context*8} shared KV',flush=True)
                    start(original,argv,case/'server.log')
                    startup=json.loads((case/'server-requests.jsonl').read_text().splitlines()[0])
                    assert startup['engine']['speculative_backend']=='none', 'Draft backend must be absent'
                    assert startup['engine']['speculative_draft_window']==0, 'Draft window must be zero'
                    atomic_json(case/'memory-ledger.json',{'engine':startup['engine'],'memory':startup['memory']})
                    event=threading.Event();thread=threading.Thread(target=telemetry,args=(case/'gpu.jsonl',event));thread.start()
                    try:
                        result=wave(case,context,image_url)
                        if args.endpoint_cache:result['followup']=followup_wave(case)
                    finally:event.set();thread.join(timeout=7)
                    samples=[json.loads(l) for l in (case/'gpu.jsonl').read_text().splitlines()]
                    memory=[float(s['sample'].split(',')[0]) for s in samples if s.get('sample')]
                    events=[json.loads(l) for l in (case/'server-requests.jsonl').read_text().splitlines()]
                    throughput=[e for e in events if e.get('event')=='throughput']
                    result.update(dtype=dtype,profile=args.profile,cuda_graph=startup['engine']['cuda_graph'],endpoint_cache=args.endpoint_cache,peak_vram_mib=max(memory),
                        max_sampled_running=max((e['scheduler']['running'] for e in throughput),default=0),
                        max_interval_average_decode_batch=max(((e['decode_batch']['average_size'] or 0) for e in throughput),default=0))
                    rows.append(result);atomic_json(out/'results.json',rows);atomic_json(case/'result.json',result)
                    print(json.dumps(result),flush=True)
                    if result['completed']!=8:break
                    if context>=49152:break
                except Exception as e:
                    failure={'dtype':dtype,'context_limit':context,'error':str(e)}
                    atomic_json(case/'failure.json',failure);print('FAILED '+json.dumps(failure),flush=True)
                    if context<=32768:break
                finally:stop(allowed)
        candidates=[r for r in rows if r['completed']==8 and r['passed']==8 and r['max_sampled_running']==8
                    and (not args.endpoint_cache or (r['followup']['passed']==8
                         and min(r['followup']['cached_tokens'])>r['context_limit']*.8))]
        if args.leave_best and candidates:
            best=max(candidates,key=lambda r:(r['context_limit'],-r['seconds']))
            case=out/f"{best['dtype']}-{best['context_limit']}"
            argv=json.loads((case/'command.json').read_text())
            argv[argv.index('--request-log-jsonl')+1]=str(out/'live-server-requests.jsonl')
            allowed.append(argv);start(original,argv,out/'live-server.log');keep=True
            atomic_json(out/'deployed.json',{'selected':best,'argv':argv,'draft_model_loaded':False})
            print('Plain decoding profile is live: '+json.dumps(best),flush=True)
            if args.showcase:
                subprocess.run([sys.executable,str(ROOT/'planet/run.py'),'--output',str(out/'showcase'),
                    '--budget','200000','--workers','8','--subdivisions','3','--radius','64','--tokens','750','--seconds','900',
                    '--seed','42','--publish',str(ROOT/'planet/web/planet.json')],check=True,timeout=1050)
    finally:
        signal.signal(signal.SIGINT,signal.SIG_IGN)
        if not keep:
            print('Restoring original inference service.',flush=True)
            stop(allowed);start(original,original['argv'],out/'restored-server.log')
            atomic_json(out/'restored.json',{'matches_original':current_argv()==original['argv']})
        else:print('Leaving the validated plain-decoding profile active; original configuration saved for rollback.',flush=True)

if __name__=='__main__':main()
