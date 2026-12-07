# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 483.88s. Output: 91,964 tokens; input: 874,319 tokens.

Aggregate output: **190.06 tok/s end to end**, 295.14 tok/s during HTTP-active intervals.

Requests: 109 attempted, 109 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 1.96.

Successful request latency (seconds): {"count": 109, "mean": 8.700868013007844, "p50": 8.194377978972625, "p95": 16.483474467578333, "max": 19.863668473029975}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 2.50 | 294 | 117.81 | 1 |

| code-build | 71.82 | 14773 | 205.71 | 22 |

| code-review | 285.23 | 63921 | 224.11 | 78 |

| quality-review | 246.11 | 2509 | 10.19 | 3 |

| shared-code-review | 462.41 | 7329 | 15.85 | 4 |

| workspace-plan | 15.16 | 3138 | 206.97 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 468,
    "memory_used_mib": {
      "count": 468,
      "mean": 32172.0,
      "p50": 32172.0,
      "p95": 32172.0,
      "max": 32172.0
    },
    "gpu_util_percent": {
      "count": 468,
      "mean": 62.99145299145299,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 468,
      "mean": 34.9508547008547,
      "p50": 29.0,
      "p95": 73.0,
      "max": 74.0
    },
    "power_watts": {
      "count": 468,
      "mean": 310.12837606837604,
      "p50": 432.04,
      "p95": 493.259,
      "max": 501.77
    },
    "temperature_c": {
      "count": 468,
      "mean": 66.46794871794872,
      "p50": 67.0,
      "p95": 74.0,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 109,
  "request_finished": 109,
  "geography_plan_accepted": 1,
  "browser_inspection": 33,
  "requirements_checked": 3,
  "base_not_ready": 2,
  "shared_code_commit": 3,
  "base_released": 1,
  "detail_assigned": 33,
  "material_defined": 4,
  "peer_module_read": 6,
  "module_measured": 50,
  "detail_commit": 15,
  "invalid_detail": 39,
  "unfinished_detail": 18,
  "modules_missing_after_build": 1,
  "review_round": 3
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
