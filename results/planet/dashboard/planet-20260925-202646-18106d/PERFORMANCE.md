# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 1197.29s. Output: 279,814 tokens; input: 1,842,002 tokens.

Aggregate output: **233.71 tok/s end to end**, 388.35 tok/s during HTTP-active intervals.

Requests: 142 attempted, 142 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 2.41.

Successful request latency (seconds): {"count": 142, "mean": 20.2901402997672, "p50": 20.5742970900028, "p95": 39.16152212997257, "max": 56.297245269990526}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 3.00 | 399 | 132.95 | 1 |

| code-build | 76.33 | 26626 | 348.83 | 23 |

| code-review | 860.24 | 224853 | 261.38 | 102 |

| quality-review | 914.87 | 8380 | 9.16 | 10 |

| shared-code-review | 74.24 | 14455 | 194.71 | 5 |

| workspace-plan | 24.99 | 5101 | 204.12 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 1158,
    "memory_used_mib": {
      "count": 1158,
      "mean": 32174.0,
      "p50": 32174.0,
      "p95": 32174.0,
      "max": 32174.0
    },
    "gpu_util_percent": {
      "count": 1158,
      "mean": 59.40759930915371,
      "p50": 99.0,
      "p95": 99.0,
      "max": 100.0
    },
    "memory_util_percent": {
      "count": 1158,
      "mean": 28.887737478411054,
      "p50": 21.0,
      "p95": 66.0,
      "max": 69.0
    },
    "power_watts": {
      "count": 1158,
      "mean": 281.0170034542314,
      "p50": 419.505,
      "p95": 492.52049999999997,
      "max": 502.14
    },
    "temperature_c": {
      "count": 1158,
      "mean": 63.50345423143351,
      "p50": 67.0,
      "p95": 75.0,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 142,
  "request_finished": 142,
  "geography_plan_accepted": 1,
  "browser_inspection": 66,
  "requirements_checked": 3,
  "base_not_ready": 2,
  "shared_code_rejected": 4,
  "unfinished_shared_review": 1,
  "shared_code_commit": 1,
  "base_released": 1,
  "detail_assigned": 57,
  "peer_module_read": 22,
  "module_measured": 81,
  "detail_commit": 52,
  "invalid_detail": 16,
  "unfinished_detail": 5,
  "review_round": 9,
  "workspace_reverted": 4
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
