# Token throughput on RTX 5090

All cases preserve eight 65,536-token slots, 524,288 aggregate KV capacity, NVFP4 KV, vision, CUDA graphs and plain decoding. DFlash is absent. Prefix reuse is disabled. Each request includes a planet screenshot and requests 1,024 output tokens. Short cases retain the three audit records; long cases use the original approximately 64k-token documents.

| Prefill chunk | Workload | Requests | Input tokens total | Output tokens/s, end to end | Full-batch decode tokens/s | Median TTFT (s) | Per-agent post-first-token tokens/s | Checks passed |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1024 | short-c1 | 1 | 586 | 79.7 | 78.6 | 0.3 | 81.9 | 1/1 |
| 1024 | short-c4 | 4 | 2,346 | 278.6 | 286.5 | 0.3 | 71.0 | 4/4 |
| 1024 | short-c8 | 8 | 4,696 | 516.0 | 545.7 | 0.5 | 66.7 | 8/8 |
| 1024 | long-r0 | 8 | 510,166 | 66.2 | 328.0 | 55.5 | 15.9 | 8/8 |
| 1024 | long-r1 | 8 | 510,166 | 65.3 | 318.9 | 56.4 | 15.7 | 8/8 |

## Definitions and limits

- **End-to-end output throughput:** API-reported generated tokens divided by synchronized batch wall time, including prefill, queuing and network overhead. Input tokens are not added to output tokens.
- **Full-batch decode throughput:** committed output tokens divided by elapsed time in server intervals of at least 0.8 seconds, with zero prefill and average decode batch equal to request count. This isolates generation while every lane is active; sample duration is recorded in JSON.
- **Per-agent post-first-token speed:** median of (output tokens minus one) divided by time from first content to stream completion. Interleaved prefill and scheduling can lower this compared with steady decode.
- **TTFT:** elapsed request time until the first nonempty streamed content.
- Checks require 1,024 generated tokens, successful streaming usage accounting, and correct early/middle/late audit markers.
- This is a bounded tuning comparison, not proof of a global hardware maximum. Two long-context repeats per configuration; short concurrency points are single measurements. It measures inference, not browser or world-editing time.

## Final service

```json
{
  "argv": [
    "/home/jc230/Projects_WSL2/5090-inference-engine/engines/binaries/upstream-20260924/ninfer-serve",
    "/home/jc230/Projects_WSL2/5090-inference-engine/models/swift-1.5/swift-1.5-qwen3.8-27b-fp8-head.ninfer",
    "--host",
    "0.0.0.0",
    "--port",
    "8080",
    "--model-id",
    "qwen3.8-27b-swift",
    "--max-context",
    "65536",
    "--kv-capacity",
    "524288",
    "--kv-dtype",
    "nvfp4",
    "--max-concurrency",
    "8",
    "--default-max-tokens",
    "1024",
    "--vision",
    "--prefill-chunk",
    "1024",
    "--request-log-jsonl",
    "/home/jc230/Projects_WSL2/5090-inference-engine/results/planet/plain-active8/live-server-requests.jsonl",
    "--no-prefix-reuse",
    "--log-stats-interval-ms",
    "1000",
    "--pending-timeout-ms",
    "300000"
  ],
  "tuned": false,
  "matches_original": true
}
```

