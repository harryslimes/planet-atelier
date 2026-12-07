#!/usr/bin/env python3
"""Report actual active-agent capacity separately from configured limits."""
import argparse
import json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();root=a.directory
rows=json.loads((root/'results.json').read_text()) if (root/'results.json').exists() else []
lines=['# Eight-agent context capacity','',
       'Plain decoding; draft model disabled; vision enabled; 1,024-token prefill chunks; retention mode is recorded in each command/ledger; CUDA graphs enabled unless recorded otherwise. Eight distinct long documents and one real planet screenshot per request, submitted together. Output is capped at 1,024 tokens to exercise sustained decode; the longer prose continuation is intentionally truncated.','',
       '| KV | Limit per agent | Actual prompt range | Shared KV | Completed / retrieval passed | Peak active¹ | Peak interval batch² | Seconds | Peak MiB³ |',
       '| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |']
for r in rows:
    lines.append(f"| {r['dtype']} | {r['context_limit']:,} | {r['min_prompt_tokens']:,}–{r['max_prompt_tokens']:,} | {r['shared_kv_capacity']:,} | {r['completed']}/8 · {r['passed']}/8 | {r['max_sampled_running']} | {r['max_interval_average_decode_batch']:.2f} | {r['seconds']:.1f} | {r['peak_vram_mib']:.0f} |")
lines += ['', '¹ Maximum engine-reported running requests from one-second scheduler samples. Client overlap alone does not qualify.',
          '² Maximum interval average of actual decode batch rows. A value of eight establishes a measured interval decoding all eight together.',
          '³ GPU memory sampled approximately twice per second during requests; startup/transient peaks may be missed.',
          '', 'The retrieval receipt checks exact random markers near the beginning, middle and end. This is a synthetic smoke test, not a broad quantization or agent-quality evaluation. Actual prompts are below the configured context limit to reserve room for image expansion, instructions and output.',
          '', 'Disabling prefix/checkpoint retention preserves active-lane state capacity but means repeated conversation history must be prefetched again. This is a material throughput tradeoff for long-lived agents. The planet harness uses compact reconstructed contexts, so its routine tasks incur less replay.',
          '', 'The earlier DFlash2 small-context sweep measures a different execution profile and is not used to claim these capacity limits. Interrupted queue-timeout/checkpoint diagnostic runs are excluded.']
for r in rows:
    if 'followup' in r:
        f=r['followup'];lines+=['',f"Endpoint reuse at {r['context_limit']:,}: {f['passed']}/8 follow-ups passed in {f['seconds']:.2f}s; cached tokens per agent: {f['cached_tokens']}."]
for path in sorted(root.glob('*/failure.json')):
    f=json.loads(path.read_text());lines+=['',f"Allocation/run failure at {f['dtype']} × {f['context_limit']:,}: {f['error']}"]
    log=path.parent/'server.log'
    if log.exists():
        errors=[l for l in log.read_text().splitlines() if 'FATAL' in l or 'ERROR' in l]
        lines += [f'`{l}`' for l in errors[-2:]]
if (root/'deployed.json').exists():
    d=json.loads((root/'deployed.json').read_text());r=d['selected'];lines+=['',f"Live profile: eight agents, {r['context_limit']:,} context limit each, {r['dtype']} KV, draft model absent. The prior service command is saved in `original-service.json`."]
if (root/'showcase/metrics.json').exists():
    r=json.loads((root/'showcase/metrics.json').read_text());lines+=['',f"Planet showcase: {r['built_regions']}/{r['total_regions']} regions, {r['review_commits']} visual reviews, {r['voxels']:,} surface voxels, {r['seconds']:.1f} seconds. Mean/max prompt tokens {r['mean_prompt_tokens']:.0f}/{r['max_prompt_tokens']}. Larger context is available to agents without forcing unnecessary material into each region task."]
(root/'REPORT.md').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
