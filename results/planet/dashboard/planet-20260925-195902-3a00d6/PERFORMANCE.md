# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 1396.28s. Output: 244,324 tokens; input: 1,880,769 tokens.

Aggregate output: **174.98 tok/s end to end**, 357.36 tok/s during HTTP-active intervals.

Requests: 204 attempted, 204 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 1.72.

Successful request latency (seconds): {"count": 204, "mean": 11.772388783126313, "p50": 11.48629345849622, "p95": 20.765600209048714, "max": 26.993294643994886}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 2.22 | 304 | 136.65 | 1 |

| code-build | 31.91 | 13605 | 426.38 | 13 |

| code-review | 1037.70 | 217535 | 209.63 | 179 |

| quality-review | 1016.68 | 8659 | 8.52 | 9 |

| shared-code-review | 7.37 | 1191 | 161.69 | 1 |

| workspace-plan | 15.12 | 3030 | 200.41 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 1350,
    "memory_used_mib": {
      "count": 1350,
      "mean": 32173.96148148148,
      "p50": 32174.0,
      "p95": 32174.0,
      "max": 32174.0
    },
    "gpu_util_percent": {
      "count": 1350,
      "mean": 48.37111111111111,
      "p50": 0.0,
      "p95": 99.0,
      "max": 100.0
    },
    "memory_util_percent": {
      "count": 1350,
      "mean": 25.487407407407407,
      "p50": 0.0,
      "p95": 70.0,
      "max": 72.0
    },
    "power_watts": {
      "count": 1350,
      "mean": 234.2949925925926,
      "p50": 155.06,
      "p95": 491.741,
      "max": 498.29
    },
    "temperature_c": {
      "count": 1350,
      "mean": 60.61851851851852,
      "p50": 63.0,
      "p95": 73.0,
      "max": 75.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 204,
  "request_finished": 204,
  "geography_plan_accepted": 1,
  "browser_inspection": 54,
  "requirements_checked": 1,
  "base_released": 1,
  "detail_assigned": 80,
  "peer_module_read": 19,
  "material_defined": 1,
  "module_measured": 121,
  "detail_commit": 73,
  "invalid_detail": 45,
  "review_round": 9,
  "shared_code_commit": 1,
  "unfinished_detail": 7
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
