# Planet benchmark measurements

Vision-enabled pilot: fixed 24-region planet, seed 17, 750 output tokens/turn, four turns per phase, fresh task contexts. Each review requires a WebGL screenshot. Single trial per configuration; this does not establish quantization equivalence or a universal optimum.

| KV | Slots | Seconds | Built / reviewed | tok/s¹ | Peak MiB² | Mean GPU %² | Mean / max prompt | Final spatial links³ |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- | --- |
| int8 | 1 | 88.9 | 24/24 · 24/24 | 191.4 | 25786 | 82.7 | 2405 / 3173 | 23/27 |
| int8 | 2 | 57.6 | 24/24 · 24/24 | 293.7 | 26452 | 94.8 | 2399 / 3153 | 23/26 |
| int8 | 4 | 42.7 | 24/24 · 24/24 | 394.4 | 27788 | 95.8 | 2411 / 3150 | 22/27 |
| int8 | 8 | 35.9 | 24/24 · 24/24 | 458.3 | 29406 | 93.5 | 2394 / 3126 | 21/28 |
| nvfp4 | 1 | 89.9 | 24/24 · 24/24 | 190.1 | 25666 | 81.5 | 2331 / 3102 | 24/30 |
| nvfp4 | 2 | 57.5 | 24/24 · 24/24 | 288.2 | 26212 | 96.8 | 2327 / 3082 | 20/26 |
| nvfp4 | 4 | 42.1 | 24/24 · 24/24 | 400.2 | 27308 | 97.2 | 2325 / 3098 | 20/27 |
| nvfp4 | 8 | 35.1 | 24/24 · 24/24 | 474.9 | 28924 | 92.8 | 2336 / 3126 | 22/27 |

¹ Generated completion tokens divided by full agent-work wall time, including planning, browser capture and review. Final voxel compilation is excluded. This is not isolated GPU decode speed.
² Sampled every ~0.5 seconds during the workload; short peaks can be missed. Includes model reservations and other GPU consumers.
³ Same-biome angular support overlaps for a cited neighboring region. This is a geometric proxy; it does not establish artistic quality. Simultaneous review can move both ends of a previously valid connection. Final results deliberately expose that.

Full JSON includes request latency, actual prompt traffic, browser inspections, errors, workload per worker and server-reported media/vision/cache metrics. Raw requests, phase snapshots, screenshots and GPU telemetry are retained in each configuration directory.

The earlier text-only pilots and failed/interrupted startup experiments use different protocols and are excluded. The installed engine supports at most eight slots. Increasing client requests above that limit does not increase its decode lanes.

Selected profile: `{"dtype":"nvfp4","slots":8,"criterion":"mean validated regions/second; full build and review required","pilot":true}`

Original service restoration: `{"argv":["/home/jc230/Projects_WSL2/5090-inference-engine/engines/binaries/upstream-20260924/ninfer-serve","/home/jc230/Projects_WSL2/5090-inference-engine/models/swift-1.5/swift-1.5-qwen3.8-27b-fp8-head.ninfer","--host","0.0.0.0","--port","8080","--model-id","qwen3.8-27b-swift","--max-context","192000","--kv-capacity","192000","--kv-dtype","int8","--max-concurrency","2","--default-max-tokens","65536","--spec","dflash2","--draft-tokens","7","--lm-head-draft","--vision","--prefill-chunk","6144","--request-log-jsonl","/home/jc230/Projects_WSL2/5090-inference-engine/results/upstream-integration-2026-09-24/requests.jsonl","--host-state-slots","2","--host-kv-mib","3072"],"matches_original":true}`
