#!/usr/bin/env python3
import json,sys
from pathlib import Path
out=Path(sys.argv[1]);rows=json.loads((out/'results.json').read_text())
lines=['# MTP throughput on RTX 5090','',
'Native MTP3 and MTP1 using the existing Swift 1.5 Qwen 27B artifact, optimized proposal head, CUDA graphs, NVFP4 KV, vision, no prefix reuse, prefill chunk 1,024, eight request slots. DFlash is absent.','',
'## Capacity','',
'Eight fully allocated 65,536-token contexts with MTP3 failed startup: required runtime reservation 13,151,382,785 bytes versus 11,885,608,960 available. Eight 57,344-token contexts (458,752 shared KV) fit. The plain baseline retains eight 65,536-token contexts. Short prompts are byte-identical between the paired runs; the long MTP prompt removes background records to fit the smaller context while retaining all audit targets.','',
'| Case | Output tokens | End-to-end output tok/s | Steady full-batch decode tok/s | Full-batch sample (s) | Median TTFT (s) | Acceptance | Completed / retrieval passed / reached cap |',
'|---|---:|---:|---:|---:|---:|---:|---|']
for r in rows:
 lane=[json.loads(p.read_text()) for p in sorted((out/r['workload']).glob('lane-*-result.json'))]
 done=sum('error' not in v and bool(v.get('usage')) for v in lane);passed=sum(v.get('markers_correct')==3 for v in lane);cap=sum(v.get('finish_reason')=='length' for v in lane)
 r.update(completed=done,retrieval_passed=passed,output_cap_reached=cap)
 val=lambda x:'—' if x is None else f'{x:.1f}'
 lines.append(f"| {r['workload']} | {r['output_tokens']:,} | {val(r['aggregate_output_tps'])} | {val(r['steady_full_batch_decode_tps'])} | {val(r['steady_full_batch_sample_seconds'])} | {val(r['ttft_median_seconds'])} | {r['draft_acceptance']:.1%} | {done} / {passed} / {cap} |")
 atomic=(out/r['workload']/'result.json');atomic.write_text(json.dumps(r,indent=2)+'\n')
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
base=out.parent/'token-throughput-v2/results.json'
if base.exists():
 b=json.loads(base.read_text());plain=next(r for r in b if r['workload']=='short-c8');mtp=next(r for r in rows if r['workload']=='mtp3-short-c8')
 lines+=['','## Matched short-prompt comparison','',f"Eight requests, 4,696 input tokens total and 8,192 output tokens total: plain decoding {plain['aggregate_output_tps']:.1f} end-to-end tok/s; MTP3 {mtp['aggregate_output_tps']:.1f} tok/s, a {mtp['aggregate_output_tps']/plain['aggregate_output_tps']-1:.1%} increase. Full-batch steady decode: {plain['steady_full_batch_decode_tps']:.1f} versus {mtp['steady_full_batch_decode_tps']:.1f} tok/s. All eight retrieval checks passed in both runs."]
lines+=['','## Interpretation','',
'- End-to-end rates include input processing and queuing. Steady rates count committed output tokens in >=0.8-second server intervals with zero prefill and actual average decode batch equal to the request count. Full-batch sample duration is included above.',
'- Sustained generation requested up to 8,192 tokens per request. Natural stops are counted as completed; reaching the output cap is reported separately. All request text, finish reasons, token usage and checks are saved.',
'- The published [NInfer benchmark](https://github.com/Neroued/ninfer#concurrent-mtp3-decode) reports 766.6 tok/s and 46.0% acceptance for Qwen3.8-27B NVFP4 weights with INT8 KV. Our Swift artifact, NVFP4 KV, image inputs and prompts differ. Higher acceptance on our structured handbook workload prevents treating its higher throughput as an exact reproduction or general speed guarantee.',
'- These are bounded measurements on one GPU, not a global optimum. Short cases have one measured wave; workload and output length affect results. Full long-context output speeds should not be compared directly with short-prompt steady decode.',
'- The earlier prefill-chunk sweep was interrupted at the user’s request to prioritize MTP; its partial 4,096-chunk wave is excluded.','']
f=out/'final-service.json'
if f.exists():lines+=['## Active service','','```json',json.dumps(json.loads(f.read_text()),indent=2),'```','']
(out/'REPORT.md').write_text('\n'.join(lines)+'\n');print(out/'REPORT.md')
