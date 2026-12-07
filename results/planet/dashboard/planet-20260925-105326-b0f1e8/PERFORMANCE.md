# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 79.07s. Output: 15,923 tokens; input: 17,729 tokens.

Aggregate output: **201.37 tok/s end to end**, 229.99 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.88.

Successful request latency (seconds): {"count": 4, "mean": 17.308404185991094, "p50": 16.62992612599919, "p95": 18.959612898585327, "max": 19.369886618980672}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 76.65 | 15923 | 207.74 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 77,
    "memory_used_mib": {
      "count": 77,
      "mean": 32145.376623376622,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32174.0
    },
    "gpu_util_percent": {
      "count": 77,
      "mean": 86.76623376623377,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 77,
      "mean": 75.81818181818181,
      "p50": 88.0,
      "p95": 88.0,
      "max": 88.0
    },
    "power_watts": {
      "count": 77,
      "mean": 437.78181818181815,
      "p50": 492.55,
      "p95": 500.71000000000004,
      "max": 501.45
    },
    "temperature_c": {
      "count": 77,
      "mean": 69.7012987012987,
      "p50": 70.0,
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
