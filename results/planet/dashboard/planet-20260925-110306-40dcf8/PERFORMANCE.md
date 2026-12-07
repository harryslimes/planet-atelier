# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 282.56s. Output: 32,768 tokens; input: 1,343 tokens.

Aggregate output: **115.97 tok/s end to end**, 115.97 tok/s during HTTP-active intervals.

Requests: 2 attempted, 1 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 1.00.

Successful request latency (seconds): {"count": 1, "mean": 176.80218013300328, "p50": 176.80218013300328, "p95": 176.80218013300328, "max": 176.80218013300328}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 282.55 | 32768 | 115.97 | 2 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 274,
    "memory_used_mib": {
      "count": 274,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 274,
      "mean": 98.66788321167883,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 274,
      "mean": 87.32846715328468,
      "p50": 88.0,
      "p95": 89.0,
      "max": 89.0
    },
    "power_watts": {
      "count": 274,
      "mean": 495.65547445255476,
      "p50": 499.525,
      "p95": 505.64349999999996,
      "max": 506.84
    },
    "temperature_c": {
      "count": 274,
      "mean": 73.53284671532846,
      "p50": 75.0,
      "p95": 77.0,
      "max": 77.0
    }
  }
}

## Validation and review events

{
  "request_started": 2,
  "request_finished": 2,
  "geography_plan_rejected": 1
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
