# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 76.10s. Output: 17,234 tokens; input: 18,104 tokens.

Aggregate output: **226.47 tok/s end to end**, 227.75 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.99.

Successful request latency (seconds): {"count": 4, "mean": 18.9179239494988, "p50": 19.015982911005267, "p95": 19.114659854606725, "max": 19.11682338200626}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 75.97 | 17234 | 226.84 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 74,
    "memory_used_mib": {
      "count": 74,
      "mean": 32174.0,
      "p50": 32174.0,
      "p95": 32174.0,
      "max": 32174.0
    },
    "gpu_util_percent": {
      "count": 74,
      "mean": 97.63513513513513,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 74,
      "mean": 86.01351351351352,
      "p50": 88.0,
      "p95": 88.0,
      "max": 88.0
    },
    "power_watts": {
      "count": 74,
      "mean": 482.6608108108108,
      "p50": 490.96000000000004,
      "p95": 501.0245,
      "max": 502.39
    },
    "temperature_c": {
      "count": 74,
      "mean": 68.51351351351352,
      "p50": 69.5,
      "p95": 75.0,
      "max": 75.0
    }
  }
}

## Validation and review events

{
  "request_started": 4,
  "request_finished": 4,
  "geography_plan_rejected": 4
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
