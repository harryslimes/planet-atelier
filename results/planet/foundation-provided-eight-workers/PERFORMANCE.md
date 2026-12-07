# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 121.67s. Output: 17,229 tokens; input: 145,145 tokens.

Aggregate output: **141.60 tok/s end to end**, 252.04 tok/s during HTTP-active intervals.

Requests: 34 attempted, 34 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 1.89.

Successful request latency (seconds): {"count": 34, "mean": 6.763462404473959, "p50": 5.991462080506608, "p95": 12.365126395564584, "max": 16.390656389005017}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 3.18 | 250 | 78.73 | 1 |

| code-build | 16.37 | 5300 | 323.80 | 15 |

| code-review | 16.39 | 5455 | 332.74 | 14 |

| quality-review | 19.64 | 1332 | 67.83 | 2 |

| workspace-plan | 24.20 | 4892 | 202.15 | 2 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 117,
    "memory_used_mib": {
      "count": 117,
      "mean": 32137.28205128205,
      "p50": 32145.0,
      "p95": 32156.0,
      "max": 32156.0
    },
    "gpu_util_percent": {
      "count": 117,
      "mean": 52.12820512820513,
      "p50": 96.0,
      "p95": 99.0,
      "max": 100.0
    },
    "memory_util_percent": {
      "count": 117,
      "mean": 38.0,
      "p50": 37.0,
      "p95": 90.0,
      "max": 90.0
    },
    "power_watts": {
      "count": 117,
      "mean": 251.8471794871795,
      "p50": 306.41,
      "p95": 482.34799999999996,
      "max": 487.21
    },
    "temperature_c": {
      "count": 117,
      "mean": 57.042735042735046,
      "p50": 56.0,
      "p95": 64.19999999999999,
      "max": 66.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 34,
  "request_finished": 34,
  "geography_plan_rejected": 1,
  "geography_plan_accepted": 1,
  "browser_inspection": 21,
  "base_released": 1,
  "detail_assigned": 16,
  "peer_module_read": 10,
  "module_measured": 15,
  "detail_commit": 15,
  "invalid_detail": 3,
  "unfinished_detail": 1
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
