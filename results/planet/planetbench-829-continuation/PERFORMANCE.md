# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 829.

Wall time: 90.84s. Output: 21,961 tokens; input: 157,766 tokens.

Aggregate output: **241.75 tok/s end to end**, 337.86 tok/s during HTTP-active intervals.

Requests: 70 attempted, 70 successful, 0 failed. Peak concurrency: 8; wall-weighted mean: 1.67.

Successful request latency (seconds): {"count": 70, "mean": 2.170777169343533, "p50": 1.6699902994878357, "p95": 4.878789259407494, "max": 6.304582209995715}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| detail-global-review | 2.25 | 244 | 108.36 | 1 |

| detail-review | 55.33 | 19769 | 357.32 | 66 |

| regional | 8.95 | 1948 | 217.71 | 3 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 88,
    "memory_used_mib": {
      "count": 88,
      "mean": 32134.0,
      "p50": 32134.0,
      "p95": 32134.0,
      "max": 32134.0
    },
    "gpu_util_percent": {
      "count": 88,
      "mean": 68.82954545454545,
      "p50": 98.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 88,
      "mean": 49.26136363636363,
      "p50": 55.0,
      "p95": 86.0,
      "max": 86.0
    },
    "power_watts": {
      "count": 88,
      "mean": 325.4818181818182,
      "p50": 430.33500000000004,
      "p95": 484.11199999999997,
      "max": 489.48
    },
    "temperature_c": {
      "count": 88,
      "mean": 64.77272727272727,
      "p50": 65.0,
      "p95": 72.0,
      "max": 74.0
    }
  }
}

## Validation and review events

{
  "invalid_detail": 14,
  "detail_commit": 28,
  "browser_inspection": 27
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
