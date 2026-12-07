# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 829.

Wall time: 234.31s. Output: 209,113 tokens; input: 483,181 tokens.

Aggregate output: **892.47 tok/s end to end**, 892.76 tok/s during HTTP-active intervals.

Requests: 318 attempted, 318 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 7.15.

Successful request latency (seconds): {"count": 318, "mean": 5.26752882174113, "p50": 5.318015114011359, "p95": 6.101336698049272, "max": 7.597451623994857}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| continental | 6.76 | 2758 | 408.01 | 4 |

| geography-plan | 2.18 | 420 | 192.23 | 1 |

| regional | 225.32 | 205935 | 913.97 | 313 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 227,
    "memory_used_mib": {
      "count": 227,
      "mean": 32134.0,
      "p50": 32134.0,
      "p95": 32134.0,
      "max": 32134.0
    },
    "gpu_util_percent": {
      "count": 227,
      "mean": 98.15418502202643,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 227,
      "mean": 66.41850220264317,
      "p50": 76.0,
      "p95": 85.0,
      "max": 86.0
    },
    "power_watts": {
      "count": 227,
      "mean": 424.2586784140969,
      "p50": 421.51,
      "p95": 500.914,
      "max": 507.21
    },
    "temperature_c": {
      "count": 227,
      "mean": 68.19823788546256,
      "p50": 71.0,
      "p95": 76.0,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "geography_plan_accepted": 1,
  "detail_commit": 194,
  "invalid_detail": 123,
  "unfinished_detail": 2
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
