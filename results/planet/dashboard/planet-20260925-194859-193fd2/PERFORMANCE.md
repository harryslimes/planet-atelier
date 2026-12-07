# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 590.01s. Output: 126,957 tokens; input: 966,195 tokens.

Aggregate output: **215.18 tok/s end to end**, 304.77 tok/s during HTTP-active intervals.

Requests: 117 attempted, 116 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 2.06.

Successful request latency (seconds): {"count": 116, "mean": 10.463529387370539, "p50": 9.407965024496661, "p95": 20.78752183751203, "max": 38.46751278801821}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 3.47 | 471 | 135.62 | 1 |

| code-build | 43.49 | 15498 | 356.37 | 24 |

| code-review | 310.31 | 77847 | 250.86 | 73 |

| quality-review | 272.86 | 2454 | 8.99 | 3 |

| shared-code-review | 572.03 | 28129 | 49.17 | 15 |

| workspace-plan | 12.48 | 2558 | 204.98 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 571,
    "memory_used_mib": {
      "count": 571,
      "mean": 32172.0,
      "p50": 32172.0,
      "p95": 32172.0,
      "max": 32172.0
    },
    "gpu_util_percent": {
      "count": 571,
      "mean": 70.11383537653239,
      "p50": 99.0,
      "p95": 99.0,
      "max": 100.0
    },
    "memory_util_percent": {
      "count": 571,
      "mean": 40.90893169877408,
      "p50": 41.0,
      "p95": 74.0,
      "max": 75.0
    },
    "power_watts": {
      "count": 571,
      "mean": 336.65031523642733,
      "p50": 438.43,
      "p95": 499.69000000000005,
      "max": 504.5
    },
    "temperature_c": {
      "count": 571,
      "mean": 68.61120840630473,
      "p50": 71.0,
      "p95": 75.0,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 117,
  "request_finished": 117,
  "geography_plan_accepted": 1,
  "browser_inspection": 51,
  "requirements_checked": 6,
  "base_not_ready": 5,
  "shared_code_rejected": 9,
  "unfinished_shared_review": 2,
  "shared_code_commit": 5,
  "base_released": 1,
  "detail_assigned": 34,
  "peer_module_read": 19,
  "material_defined": 1,
  "invalid_detail": 25,
  "module_measured": 45,
  "detail_commit": 26,
  "unfinished_detail": 8,
  "review_round": 3
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
