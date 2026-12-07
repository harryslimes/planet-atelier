# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 235.57s. Output: 37,702 tokens; input: 336,702 tokens.

Aggregate output: **160.04 tok/s end to end**, 277.38 tok/s during HTTP-active intervals.

Requests: 43 attempted, 43 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 1.67.

Successful request latency (seconds): {"count": 43, "mean": 9.149815821096972, "p50": 6.358799233043101, "p95": 23.581523536698658, "max": 26.089476384047884}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| base-checkpoint | 2.81 | 385 | 136.90 | 1 |

| code-build | 187.15 | 33529 | 179.16 | 41 |

| workspace-plan | 19.51 | 3788 | 194.12 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 228,
    "memory_used_mib": {
      "count": 228,
      "mean": 32171.78947368421,
      "p50": 32172.0,
      "p95": 32172.0,
      "max": 32172.0
    },
    "gpu_util_percent": {
      "count": 228,
      "mean": 57.469298245614034,
      "p50": 98.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 228,
      "mean": 38.333333333333336,
      "p50": 34.0,
      "p95": 82.0,
      "max": 83.0
    },
    "power_watts": {
      "count": 228,
      "mean": 276.719649122807,
      "p50": 412.925,
      "p95": 490.241,
      "max": 495.58
    },
    "temperature_c": {
      "count": 228,
      "mean": 62.55263157894737,
      "p50": 63.0,
      "p95": 71.0,
      "max": 74.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 43,
  "request_finished": 43,
  "geography_plan_accepted": 1,
  "browser_inspection": 15,
  "requirements_checked": 1,
  "base_released": 1,
  "detail_assigned": 11,
  "peer_module_read": 8,
  "module_measured": 12,
  "invalid_detail": 10,
  "unfinished_detail": 4,
  "detail_commit": 7
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
