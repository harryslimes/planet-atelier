# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 50.71s. Output: 19,535 tokens; input: 103,920 tokens.

Aggregate output: **385.24 tok/s end to end**, 389.20 tok/s during HTTP-active intervals.

Requests: 21 attempted, 21 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 3.59.

Successful request latency (seconds): {"count": 21, "mean": 8.667691795858056, "p50": 6.549583080020966, "p95": 21.916243451007176, "max": 24.0328291549813}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| code-build | 33.47 | 16214 | 484.37 | 20 |

| workspace-plan | 17.04 | 3321 | 194.86 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 50,
    "memory_used_mib": {
      "count": 50,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 50,
      "mean": 96.54,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 50,
      "mean": 74.34,
      "p50": 82.5,
      "p95": 89.0,
      "max": 89.0
    },
    "power_watts": {
      "count": 50,
      "mean": 437.6854,
      "p50": 457.44,
      "p95": 492.489,
      "max": 494.75
    },
    "temperature_c": {
      "count": 50,
      "mean": 64.92,
      "p50": 65.0,
      "p95": 71.0,
      "max": 73.0
    }
  }
}

## Validation and review events

{
  "request_started": 21,
  "request_finished": 21,
  "geography_plan_accepted": 1,
  "detail_assigned": 9,
  "peer_module_read": 9,
  "material_defined": 2,
  "unfinished_detail": 2,
  "detail_commit": 7,
  "invalid_detail": 2
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
