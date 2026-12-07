# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 933.

Wall time: 277.52s. Output: 221,863 tokens; input: 641,796 tokens.

Aggregate output: **799.46 tok/s end to end**, 863.93 tok/s during HTTP-active intervals.

Requests: 360 attempted, 360 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 6.56.

Successful request latency (seconds): {"count": 360, "mean": 5.055204577464125, "p50": 5.55128008450265, "p95": 7.11721589123772, "max": 13.583355604001554}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| continental | 10.86 | 3672 | 338.05 | 5 |

| detail-global-review | 2.09 | 216 | 103.34 | 1 |

| detail-review | 41.24 | 19650 | 476.48 | 71 |

| geography-plan | 2.41 | 369 | 153.22 | 1 |

| regional | 200.90 | 197956 | 985.35 | 282 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 268,
    "memory_used_mib": {
      "count": 268,
      "mean": 32146.95895522388,
      "p50": 32147.0,
      "p95": 32147.0,
      "max": 32147.0
    },
    "gpu_util_percent": {
      "count": 268,
      "mean": 91.04850746268657,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 268,
      "mean": 48.87313432835821,
      "p50": 56.0,
      "p95": 70.0,
      "max": 74.0
    },
    "power_watts": {
      "count": 268,
      "mean": 399.9399253731343,
      "p50": 425.15,
      "p95": 460.179,
      "max": 480.92
    },
    "temperature_c": {
      "count": 268,
      "mean": 70.36940298507463,
      "p50": 73.0,
      "p95": 76.64999999999998,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "request_started": 360,
  "request_finished": 360,
  "geography_plan_accepted": 1,
  "detail_assigned": 222,
  "detail_commit": 222,
  "invalid_detail": 109,
  "browser_wait": 27,
  "browser_inspection": 27
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
