# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 218.78s. Output: 39,421 tokens; input: 131,705 tokens.

Aggregate output: **180.18 tok/s end to end**, 225.79 tok/s during HTTP-active intervals.

Requests: 19 attempted, 19 successful, 0 failed. Peak concurrency: 2; wall-weighted mean: 0.93.

Successful request latency (seconds): {"count": 19, "mean": 10.71633715279045, "p50": 12.35859563498525, "p95": 19.814080003713023, "max": 20.89938038898981}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 80.79 | 2065 | 25.56 | 4 |

| code-build | 41.88 | 10981 | 262.18 | 5 |

| code-review | 39.62 | 10176 | 256.85 | 3 |

| quality-review | 16.58 | 1575 | 94.99 | 2 |

| shared-code-review | 70.34 | 11293 | 160.54 | 4 |

| workspace-plan | 16.35 | 3331 | 203.78 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 212,
    "memory_used_mib": {
      "count": 212,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 212,
      "mean": 84.66509433962264,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 212,
      "mean": 71.18867924528301,
      "p50": 88.0,
      "p95": 90.0,
      "max": 90.0
    },
    "power_watts": {
      "count": 212,
      "mean": 398.6595283018868,
      "p50": 450.365,
      "p95": 500.81550000000004,
      "max": 502.63
    },
    "temperature_c": {
      "count": 212,
      "mean": 69.10849056603773,
      "p50": 70.0,
      "p95": 76.0,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 19,
  "request_finished": 19,
  "geography_plan_accepted": 1,
  "browser_inspection": 14,
  "base_not_ready": 3,
  "shared_code_commit": 3,
  "shared_code_rejected": 1,
  "base_released": 1,
  "detail_assigned": 4,
  "peer_module_read": 2,
  "module_measured": 4,
  "detail_commit": 4,
  "invalid_detail": 2
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
