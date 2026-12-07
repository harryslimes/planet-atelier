# PlanetBench — Aethelgard: The Tri-Climate Sphere

## Result

481,231 exposed voxels; 1,560 agent-authored features; 192 completed regions.
All geography checks pass; the local model approved its WebGL visual review.

## Performance (build plus continuation)

| Measurement | Result |
|---|---:|
| Active invocation wall time | 325.15 s |
| Aggregate output throughput | 710.67 tok/s |
| Throughput during HTTP-active intervals | 772.22 tok/s |
| Output / input tokens | 231,074 / 640,947 |
| Request latency p50 / p95 | 5.21 / 6.04 s |
| Peak / mean concurrent requests | 8 / 5.62 |
| HTTP requests / errors | 388 / 0 |
| Rejected terrain proposals | 137 |
| GPU mean utilization | 89.96% |
| Peak device VRAM (includes reserved KV) | 31.38 GiB |

## Attribution and run history

Agents authored the plan and terrain, repaired the incomplete region, and performed browser review. No terrain recipe was manually edited. The brief's character cap was removed before this build; planning had a 4,096-token output budget within the server's 57,344-token context capacity.

The initial PlanetBench invocation stopped at 191/192 regions. The external assistant then improved retry feedback to include rejected proposals and enabled resume for incomplete regions. Its continuation repaired the region and completed review. Consequently this is a development run with recorded intervention, not a frozen-harness model score. Both invocations, including their costs and source hashes, are listed in performance.json.

The two earlier pre-fix attempts (detail-v4-benchmark and detail-v4-benchmark-retry) are retained separately; they are not included in these totals. The former failed the old brief constraint; the latter was interrupted. External debugging time between invocations is excluded from the displayed 325 seconds.

Non-streaming HTTP latency includes queueing, prefill, decode and transport. HTTP-active throughput is not pure decode throughput. TTFT, inter-token latency and MTP acceptance are not measured. GPU samples cover the whole device. Full per-invocation reports, request archives, GPU samples and model-server configuration are retained under results/planet.
