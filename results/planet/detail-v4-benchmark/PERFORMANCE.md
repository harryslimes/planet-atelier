# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 829.

Wall time: 13.44s. Output: 2,495 tokens; input: 2,422 tokens.

Aggregate output: **185.70 tok/s end to end**, 185.80 tok/s during HTTP-active intervals.

Requests: 5 attempted, 5 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 1.00.

Successful request latency (seconds): {"count": 5, "mean": 2.685633262206102, "p50": 2.7012711920251604, "p95": 2.7034058154094964, "max": 2.703600742010167}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| geography-plan | 13.43 | 2495 | 185.79 | 5 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 13,
    "memory_used_mib": {
      "count": 13,
      "mean": 32132.76923076923,
      "p50": 32134.0,
      "p95": 32134.0,
      "max": 32134.0
    },
    "gpu_util_percent": {
      "count": 13,
      "mean": 91.23076923076923,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 13,
      "mean": 78.0,
      "p50": 86.0,
      "p95": 86.0,
      "max": 86.0
    },
    "power_watts": {
      "count": 13,
      "mean": 434.53153846153845,
      "p50": 476.72,
      "p95": 481.634,
      "max": 481.82
    },
    "temperature_c": {
      "count": 13,
      "mean": 58.0,
      "p50": 59.0,
      "p95": 62.0,
      "max": 62.0
    }
  }
}

## Validation and review events

{
  "geography_plan_rejected": 5
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
