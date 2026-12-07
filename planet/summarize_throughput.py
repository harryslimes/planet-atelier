#!/usr/bin/env python3
"""Build a readable report from measured throughput artifacts."""
import json,sys
from pathlib import Path
out=Path(sys.argv[1]);rows=json.loads((out/'results.json').read_text())
lines=['# Token throughput on RTX 5090','',
'All cases preserve eight 65,536-token slots, 524,288 aggregate KV capacity, NVFP4 KV, vision, CUDA graphs and plain decoding. DFlash is absent. Prefix reuse is disabled. Each request includes a planet screenshot and requests 1,024 output tokens. Short cases retain the three audit records; long cases use the original approximately 64k-token documents.','',
'| Prefill chunk | Workload | Requests | Input tokens total | Output tokens/s, end to end | Full-batch decode tokens/s | Median TTFT (s) | Per-agent post-first-token tokens/s | Checks passed |',
'|---:|---|---:|---:|---:|---:|---:|---:|---:|']
fmt=lambda v:'—' if v is None else f'{v:.1f}'
for r in rows:
 lines.append(f"| {r['prefill_chunk']} | {r['workload']} | {r['concurrency']} | {r['input_tokens']:,} | {fmt(r['aggregate_output_tps'])} | {fmt(r['steady_full_batch_decode_tps'])} | {fmt(r['ttft_median_seconds'])} | {fmt(r['per_agent_post_first_token_tps_median'])} | {r['successful']}/{r['concurrency']} |")
lines+=['','## Definitions and limits','',
'- **End-to-end output throughput:** API-reported generated tokens divided by synchronized batch wall time, including prefill, queuing and network overhead. Input tokens are not added to output tokens.',
'- **Full-batch decode throughput:** committed output tokens divided by elapsed time in server intervals of at least 0.8 seconds, with zero prefill and average decode batch equal to request count. This isolates generation while every lane is active; sample duration is recorded in JSON.',
'- **Per-agent post-first-token speed:** median of (output tokens minus one) divided by time from first content to stream completion. Interleaved prefill and scheduling can lower this compared with steady decode.',
'- **TTFT:** elapsed request time until the first nonempty streamed content.',
'- Checks require 1,024 generated tokens, successful streaming usage accounting, and correct early/middle/late audit markers.',
'- This is a bounded tuning comparison, not proof of a global hardware maximum. Two long-context repeats per configuration; short concurrency points are single measurements. It measures inference, not browser or world-editing time.','']
for filename,title in [('selection.json','Selection'),('tuning-failure.json','Tuning failure'),('final-service.json','Final service')]:
 p=out/filename
 if p.exists():lines+=['## '+title,'','```json',json.dumps(json.loads(p.read_text()),indent=2),'```','']
(out/'REPORT.md').write_text('\n'.join(lines)+'\n')
print(out/'REPORT.md')
