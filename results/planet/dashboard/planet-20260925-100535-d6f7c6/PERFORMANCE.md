# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 1262364521.

Wall time: 341.05s. Output: 228,934 tokens; input: 670,426 tokens.

Aggregate output: **671.27 tok/s end to end**, 760.58 tok/s during HTTP-active intervals.

Requests: 373 attempted, 373 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 5.31.

Successful request latency (seconds): {"count": 373, "mean": 4.851753341727397, "p50": 5.369473629019922, "p95": 6.936690343817463, "max": 13.953222860000096}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| continental | 3.86 | 2110 | 546.36 | 3 |

| detail-global-review | 2.11 | 210 | 99.44 | 1 |

| detail-review | 85.43 | 19862 | 232.49 | 76 |

| geography-plan | 2.10 | 364 | 173.22 | 1 |

| regional | 211.09 | 206388 | 977.71 | 292 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 330,
    "memory_used_mib": {
      "count": 330,
      "mean": 32147.0,
      "p50": 32147.0,
      "p95": 32147.0,
      "max": 32147.0
    },
    "gpu_util_percent": {
      "count": 330,
      "mean": 86.38787878787879,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 330,
      "mean": 52.415151515151514,
      "p50": 65.0,
      "p95": 77.0,
      "max": 78.0
    },
    "power_watts": {
      "count": 330,
      "mean": 391.6031212121212,
      "p50": 430.105,
      "p95": 499.719,
      "max": 508.41
    },
    "temperature_c": {
      "count": 330,
      "mean": 71.87878787878788,
      "p50": 73.0,
      "p95": 77.55000000000001,
      "max": 79.0
    }
  }
}

## Validation and review events

{
  "request_started": 373,
  "request_finished": 373,
  "geography_plan_accepted": 1,
  "detail_assigned": 222,
  "detail_commit": 221,
  "invalid_detail": 123,
  "browser_wait": 27,
  "browser_inspection": 27,
  "unfinished_detail": 1
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
