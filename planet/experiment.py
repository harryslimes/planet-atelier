#!/usr/bin/env python3
"""Bounded inference sweep; restores the exact original service in finally."""
import argparse
import hashlib
import json
import shlex
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bench'))
from swift15.switch_server import current_argv, prop, start, stop as base_stop
from world import atomic_json


def stop(allowed):
    actual=current_argv()
    if actual is not None and actual not in allowed:
        raise RuntimeError('Refusing to stop an unexpected service configuration')
    result=subprocess.run(['systemctl','--user','stop','ninfer-swift-temporary.service'],capture_output=True,timeout=45)
    if result.returncode and not (result.returncode==5 and actual is None):result.check_returncode()
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        alive=subprocess.run(['pgrep','-x','ninfer-serve'],capture_output=True).returncode==0
        with socket.socket() as sock:
            sock.settimeout(.5)
            listening=sock.connect_ex(('127.0.0.1',8080))==0
        if not alive and not listening:return
        time.sleep(.5)
    raise TimeoutError('Server process or listener did not stop')


def snapshot():
    argv=current_argv()
    if not argv or '--model-id' not in argv or argv[argv.index('--model-id')+1]!='qwen3.8-27b-swift':
        raise RuntimeError('Expected Swift service is not running')
    if prop('CPUQuotaPerSecUSec')!='1.500000s':raise RuntimeError('Unexpected CPU limit')
    return dict(argv=argv,cwd=prop('WorkingDirectory'),environment=shlex.split(prop('Environment')),
        properties={**{k:prop(k) for k in ['MemoryMax','MemorySwapMax','IOWeight','Nice','Restart']},
                    'CPUQuota':'150%','IOSchedulingClass':'idle'},
        binary_sha256=hashlib.sha256(Path(argv[0]).read_bytes()).hexdigest())


def config(saved,dtype,slots,capacity,log):
    argv=list(saved['argv'])
    if '--vision' not in argv:argv.append('--vision')
    changes={'--max-context':'8192','--kv-capacity':str(min(capacity,8192*slots)),'--kv-dtype':dtype,
             '--max-concurrency':str(slots),'--default-max-tokens':'1024',
             '--host-kv-mib':'0','--host-state-slots':'0','--request-log-jsonl':str(log)}
    for k,v in changes.items():
        if k in argv:argv[argv.index(k)+1]=v
        else:argv.extend([k,v])
    return argv


def telemetry(path,event):
    with path.open('w') as f:
        while not event.is_set():
            try:
                r=subprocess.run(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
                f.write(json.dumps({'time':time.time(),'sample':r.stdout.strip(),'error':r.stderr.strip()})+'\n');f.flush()
            except Exception as e:f.write(json.dumps({'error':str(e)})+'\n')
            event.wait(.5)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True);p.add_argument('--slots',type=int,nargs='+',default=[1,2,4,8])
    p.add_argument('--dtypes',nargs='+',default=['int8','nvfp4']);p.add_argument('--capacity',type=int,default=32768)
    p.add_argument('--subdivisions',type=int,default=2);p.add_argument('--repeats',type=int,default=1)
    p.add_argument('--showcase',action='store_true');args=p.parse_args()
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    saved=snapshot();atomic_json(out/'original-service.json',saved)
    results=[];allowed=[saved['argv']]
    try:
        stop(allowed)
        for dtype in args.dtypes:
            for slots in args.slots:
                case=out/f'{dtype}-c{slots}';case.mkdir()
                argv=config(saved,dtype,slots,args.capacity,case/'server-requests.jsonl')
                allowed.append(argv);atomic_json(case/'command.json',argv)
                try:
                    print(f'START {dtype} concurrency {slots}',flush=True)
                    start(saved,argv,case/'server.log')
                    event=threading.Event();t=threading.Thread(target=telemetry,args=(case/'gpu.jsonl',event));t.start()
                    try:
                        for repeat in range(args.repeats):
                            run=case/f'run-{repeat}'
                            cmd=[sys.executable,str(ROOT/'planet/run.py'),'--output',str(run),'--workers',str(slots),
                                 '--subdivisions',str(args.subdivisions),'--radius','24','--tokens','750','--seconds','300',
                                 '--seed',str(17+repeat)]
                            with (case/f'client-{repeat}.log').open('w') as log:
                                subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=420)
                            metrics=json.loads((run/'metrics.json').read_text())
                            results.append(dict(dtype=dtype,slots=slots,repeat=repeat,**metrics))
                            atomic_json(out/'results.json',results)
                            print(f"DONE {dtype} c{slots}: {metrics['seconds']:.1f}s, {metrics['output_tokens_per_second']:.1f} tok/s, {metrics['built_regions']}/{metrics['total_regions']} regions",flush=True)
                            if metrics['request_errors']:raise RuntimeError('Request errors; stop growing this dtype')
                    finally:event.set();t.join(timeout=7)
                except Exception as e:
                    atomic_json(case/'failure.json',{'error':str(e)});print(f'FAILED {dtype} c{slots}: {e}',flush=True)
                    break
                finally:stop(allowed)
        successful=[r for r in results if r['built_regions']==r['total_regions'] and r['request_errors']==0 and r['review_commits']==r['total_regions']]
        if successful:
            # Pilot selection by validated task throughput, not token verbosity.
            configs={}
            for r in successful:configs.setdefault((r['dtype'],r['slots']),[]).append(r['valid_regions_per_second'])
            dtype,slots=max(configs,key=lambda k:sum(configs[k])/len(configs[k]))
            atomic_json(out/'selected.json',dict(dtype=dtype,slots=slots,criterion='mean validated regions/second; full build and review required',pilot=args.repeats<3))
            if args.showcase:
                case=out/'showcase';case.mkdir()
                argv=config(saved,dtype,slots,args.capacity,case/'server-requests.jsonl');allowed.append(argv)
                start(saved,argv,case/'server.log')
                subprocess.run([sys.executable,str(ROOT/'planet/run.py'),'--output',str(case/'run'),'--workers',str(slots),
                    '--subdivisions','3','--radius','64','--tokens','750','--seconds','900','--seed','42',
                    '--publish',str(ROOT/'planet/web/planet.json')],check=True,timeout=1050)
    finally:
        signal.signal(signal.SIGINT,signal.SIG_IGN)
        print('Restoring original inference service.',flush=True)
        stop(allowed);start(saved,saved['argv'],out/'restored-server.log')
        atomic_json(out/'restored.json',{'argv':current_argv(),'matches_original':current_argv()==saved['argv']})

if __name__=='__main__':main()
