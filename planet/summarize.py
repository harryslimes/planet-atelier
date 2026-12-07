#!/usr/bin/env python3
"""Summarize retained measurements without inferring quality from tokens/sec."""
import argparse
import json
import statistics
from pathlib import Path


def quantile(values,q):
    if not values:return 0
    return sorted(values)[round((len(values)-1)*q)]


def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);args=p.parse_args();root=args.directory
    rows=json.loads((root/'results.json').read_text())
    for r in rows:
        case=root/f"{r['dtype']}-c{r['slots']}"
        samples=[]
        for line in (case/'gpu.jsonl').read_text().splitlines():
            try:samples.append([float(x) for x in json.loads(line)['sample'].split(',')])
            except (ValueError,KeyError):pass
        r['sampled_peak_vram_mib']=max((s[0] for s in samples),default=None)
        r['sampled_mean_gpu_percent']=statistics.mean(s[1] for s in samples) if samples else None
        records=[]
        for file in sorted((case/f"run-{r['repeat']}").glob('request-*.json')):
            records.append(json.loads(file.read_text()))
        r['client_latency_p50']=quantile([v['seconds'] for v in records],.5)
        r['client_latency_p95']=quantile([v['seconds'] for v in records],.95)
        server=[];throughput=[]
        for line in (case/'server-requests.jsonl').read_text().splitlines():
            try:
                value=json.loads(line)
                if value.get('event')=='request_done':server.append(value)
                if value.get('event')=='throughput':throughput.append(value)
            except ValueError:pass
        r['max_sampled_running']=max((v['scheduler']['running'] for v in throughput),default=0)
        rounds=sum(v['decode_batch']['rounds'] for v in throughput)
        r['mean_decode_batch']=sum(v['decode_batch']['row_rounds'] for v in throughput)/max(1,rounds)
        r['server_media_requests']=sum(x['request'].get('media_item_count',0)>0 for x in server)
        r['server_vision_seconds_sum']=sum(x['timings_seconds'].get('vision',0) for x in server)
        r['server_cached_tokens']=sum(x['result'].get('prefix_cache_hit_tokens',0) for x in server)
    (root/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
    text=['# Planet benchmark measurements','',
        'Vision-enabled pilot: fixed 24-region planet, seed 17, 750 output tokens/turn, four turns per phase, fresh task contexts. Each review requires a WebGL screenshot. Single trial per configuration; this does not establish quantization equivalence or a universal optimum.','',
        '| KV | Slots | Seconds | Built / reviewed | tok/s¹ | Peak MiB² | Mean GPU %² | Mean / max prompt | Final spatial links³ |',
        '| --- | ---: | ---: | --- | ---: | ---: | ---: | --- | --- |']
    for r in rows:
        c=r['after_review']
        text.append(f"| {r['dtype']} | {r['slots']} | {r['seconds']:.1f} | {r['built_regions']}/{r['total_regions']} · {r['review_commits']}/{r['total_regions']} | {r['output_tokens_per_second']:.1f} | {r['sampled_peak_vram_mib']:.0f} | {r['sampled_mean_gpu_percent']:.1f} | {r['mean_prompt_tokens']:.0f} / {r['max_prompt_tokens']} | {c['spatially_supported_links']}/{c['cited_neighbor_links']} |")
    text += ['', '¹ Generated completion tokens divided by full agent-work wall time, including planning, browser capture and review. Final voxel compilation is excluded. This is not isolated GPU decode speed.',
        '² Sampled every ~0.5 seconds during the workload; short peaks can be missed. Includes model reservations and other GPU consumers.',
        '³ Same-biome angular support overlaps for a cited neighboring region. This is a geometric proxy; it does not establish artistic quality. Simultaneous review can move both ends of a previously valid connection. Final results deliberately expose that.',
        '', 'Full JSON includes request latency, actual prompt traffic, browser inspections, errors, workload per worker and server-reported media/vision/cache metrics. Raw requests, phase snapshots, screenshots and GPU telemetry are retained in each configuration directory.',
        '', 'The earlier text-only pilots and failed/interrupted startup experiments use different protocols and are excluded. The installed engine supports at most eight slots. Increasing client requests above that limit does not increase its decode lanes.']
    for path in sorted(root.glob('*/failure.json')):
        text+=['',f"Failure `{path.parent.name}`: {json.loads(path.read_text())['error']}"]
    if (root/'selected.json').exists():text+=['','Selected profile: `'+(root/'selected.json').read_text().strip()+'`']
    if (root/'restored.json').exists():text+=['','Original service restoration: `'+(root/'restored.json').read_text().strip()+'`']
    (root/'REPORT.md').write_text('\n'.join(text)+'\n')
    print('\n'.join(text))

if __name__=='__main__':main()
