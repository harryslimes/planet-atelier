# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 68.72s. Output: 13,185 tokens; input: 20,792 tokens.

Aggregate output: **191.87 tok/s end to end**, 193.20 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.99.

Successful request latency (seconds): {"count": 4, "mean": 17.061500113988586, "p50": 15.7639123229892, "p95": 24.000633135232782, "max": 25.040372661984293}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| foundation-build | 68.60 | 13185 | 192.20 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 67,
    "memory_used_mib": {
      "count": 67,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 67,
      "mean": 98.85074626865672,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 67,
      "mean": 80.77611940298507,
      "p50": 88.0,
      "p95": 89.0,
      "max": 89.0
    },
    "power_watts": {
      "count": 67,
      "mean": 440.05,
      "p50": 424.21,
      "p95": 492.645,
      "max": 497.37
    },
    "temperature_c": {
      "count": 67,
      "mean": 69.5223880597015,
      "p50": 70.0,
      "p95": 74.0,
      "max": 75.0
    }
  }
}

## Validation and review events

{
  "request_started": 4,
  "request_finished": 4,
  "foundation_rejected": 4
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
