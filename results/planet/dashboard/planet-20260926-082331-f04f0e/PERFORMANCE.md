# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 3600.03s. Output: 1,088,836 tokens; input: 1,366,613 tokens.

Aggregate output: **302.45 tok/s end to end**, 361.36 tok/s during HTTP-active intervals.

Requests: 154 attempted, 154 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 2.08.

Successful request latency (seconds): {"count": 154, "mean": 48.612820736512425, "p50": 34.69956283349893, "p95": 129.37721866844805, "max": 241.1348957779701}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 4.96 | 690 | 139.17 | 1 |

| code-build | 84.22 | 59385 | 705.14 | 13 |

| code-review | 2843.26 | 714705 | 251.37 | 121 |

| quality-review | 2649.99 | 40907 | 15.44 | 9 |

| shared-code-review | 2794.41 | 202143 | 72.34 | 8 |

| workspace-plan | 370.41 | 71006 | 191.70 | 2 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 3481,
    "memory_used_mib": {
      "count": 3481,
      "mean": 32157.0,
      "p50": 32157.0,
      "p95": 32157.0,
      "max": 32157.0
    },
    "gpu_util_percent": {
      "count": 3481,
      "mean": 82.8632576845734,
      "p50": 99.0,
      "p95": 99.0,
      "max": 100.0
    },
    "memory_util_percent": {
      "count": 3481,
      "mean": 68.66072967538064,
      "p50": 86.0,
      "p95": 88.0,
      "max": 99.0
    },
    "power_watts": {
      "count": 3481,
      "mean": 398.2492645791439,
      "p50": 482.71,
      "p95": 502.04,
      "max": 505.41
    },
    "temperature_c": {
      "count": 3481,
      "mean": 70.24418270611893,
      "p50": 73.0,
      "p95": 77.0,
      "max": 78.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 154,
  "request_finished": 154,
  "geography_plan_rejected": 1,
  "geography_plan_accepted": 1,
  "browser_inspection": 67,
  "requirements_checked": 2,
  "base_not_ready": 1,
  "shared_code_commit": 6,
  "base_released": 1,
  "detail_assigned": 56,
  "module_measured": 113,
  "detail_commit": 44,
  "invalid_detail": 5,
  "review_round": 9,
  "shared_code_rejected": 2,
  "unfinished_detail": 12,
  "workspace_reverted": 3,
  "peer_module_read": 1
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
