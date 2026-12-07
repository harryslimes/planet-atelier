# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 275.34s. Output: 43,125 tokens; input: 187,984 tokens.

Aggregate output: **156.62 tok/s end to end**, 419.12 tok/s during HTTP-active intervals.

Requests: 34 attempted, 34 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 1.35.

Successful request latency (seconds): {"count": 34, "mean": 10.913049087116686, "p50": 11.835939719007001, "p95": 18.236381383187833, "max": 19.54250688198954}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| code-build | 30.42 | 16399 | 539.02 | 12 |

| code-review | 65.53 | 21135 | 322.52 | 18 |

| quality-review | 175.44 | 2270 | 12.94 | 3 |

| workspace-plan | 17.01 | 3321 | 195.21 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 267,
    "memory_used_mib": {
      "count": 267,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 267,
      "mean": 36.756554307116104,
      "p50": 0.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 267,
      "mean": 28.131086142322097,
      "p50": 0.0,
      "p95": 89.0,
      "max": 89.0
    },
    "power_watts": {
      "count": 267,
      "mean": 179.6298127340824,
      "p50": 21.06,
      "p95": 487.736,
      "max": 493.33
    },
    "temperature_c": {
      "count": 267,
      "mean": 56.20973782771536,
      "p50": 57.0,
      "p95": 69.0,
      "max": 71.0
    }
  }
}

## Validation and review events

{
  "request_started": 34,
  "request_finished": 34,
  "geography_plan_accepted": 1,
  "detail_assigned": 21,
  "material_defined": 2,
  "peer_module_read": 2,
  "detail_commit": 21,
  "invalid_detail": 2,
  "browser_inspection": 23
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
