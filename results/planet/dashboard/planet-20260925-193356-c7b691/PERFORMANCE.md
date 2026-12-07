# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 163.90s. Output: 40,156 tokens; input: 263,257 tokens.

Aggregate output: **245.00 tok/s end to end**, 299.82 tok/s during HTTP-active intervals.

Requests: 29 attempted, 29 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 2.28.

Successful request latency (seconds): {"count": 29, "mean": 12.873779231997544, "p50": 11.861371763981879, "p95": 24.1699042331893, "max": 27.401920392992906}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 3.10 | 356 | 114.84 | 1 |

| code-build | 92.49 | 31334 | 338.78 | 26 |

| shared-code-review | 12.97 | 2820 | 217.49 | 1 |

| workspace-plan | 27.40 | 5646 | 206.04 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 159,
    "memory_used_mib": {
      "count": 159,
      "mean": 32172.0,
      "p50": 32172.0,
      "p95": 32172.0,
      "max": 32172.0
    },
    "gpu_util_percent": {
      "count": 159,
      "mean": 79.74213836477988,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 159,
      "mean": 49.35220125786164,
      "p50": 71.0,
      "p95": 74.0,
      "max": 74.0
    },
    "power_watts": {
      "count": 159,
      "mean": 381.38440251572325,
      "p50": 454.93,
      "p95": 496.129,
      "max": 499.31
    },
    "temperature_c": {
      "count": 159,
      "mean": 65.89308176100629,
      "p50": 67.0,
      "p95": 74.0,
      "max": 75.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 29,
  "request_finished": 29,
  "geography_plan_accepted": 1,
  "browser_inspection": 9,
  "requirements_checked": 2,
  "base_not_ready": 1,
  "shared_code_commit": 1,
  "base_released": 1,
  "detail_assigned": 10,
  "peer_module_read": 8,
  "material_defined": 1,
  "invalid_detail": 7,
  "module_measured": 9,
  "detail_commit": 8,
  "unfinished_detail": 2
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
