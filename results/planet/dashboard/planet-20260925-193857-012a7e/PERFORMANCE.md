# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 84.49s. Output: 12,457 tokens; input: 38,439 tokens.

Aggregate output: **147.43 tok/s end to end**, 210.59 tok/s during HTTP-active intervals.

Requests: 7 attempted, 7 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.70.

Successful request latency (seconds): {"count": 7, "mean": 8.450493908570413, "p50": 6.462110028020106, "p95": 12.463863344292621, "max": 12.8447483269847}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| shared-code-review | 34.73 | 4745 | 136.63 | 4 |

| workspace-plan | 35.75 | 7712 | 215.70 | 3 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 82,
    "memory_used_mib": {
      "count": 82,
      "mean": 32172.0,
      "p50": 32172.0,
      "p95": 32172.0,
      "max": 32172.0
    },
    "gpu_util_percent": {
      "count": 82,
      "mean": 69.20731707317073,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 82,
      "mean": 49.6219512195122,
      "p50": 74.0,
      "p95": 75.0,
      "max": 76.0
    },
    "power_watts": {
      "count": 82,
      "mean": 353.00658536585365,
      "p50": 487.375,
      "p95": 495.803,
      "max": 497.61
    },
    "temperature_c": {
      "count": 82,
      "mean": 67.10975609756098,
      "p50": 69.0,
      "p95": 72.0,
      "max": 72.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 7,
  "request_finished": 7,
  "geography_plan_rejected": 2,
  "geography_plan_accepted": 1,
  "browser_inspection": 16,
  "requirements_checked": 4,
  "base_not_ready": 4,
  "shared_code_commit": 3,
  "shared_code_rejected": 1
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
