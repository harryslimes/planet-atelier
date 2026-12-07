# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 0.13s. Output: 0 tokens; input: 0 tokens.

Aggregate output: **0.00 tok/s end to end**, 0.00 tok/s during HTTP-active intervals.

Requests: 0 attempted, 0 successful, 0 failed. Peak concurrency: 0; wall-weighted mean: 0.00.

Successful request latency (seconds): {"count": 0, "mean": null, "p50": null, "p95": null, "max": null}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 1,
    "memory_used_mib": {
      "count": 1,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 1,
      "mean": 0.0,
      "p50": 0.0,
      "p95": 0.0,
      "max": 0.0
    },
    "memory_util_percent": {
      "count": 1,
      "mean": 0.0,
      "p50": 0.0,
      "p95": 0.0,
      "max": 0.0
    },
    "power_watts": {
      "count": 1,
      "mean": 14.86,
      "p50": 14.86,
      "p95": 14.86,
      "max": 14.86
    },
    "temperature_c": {
      "count": 1,
      "mean": 46.0,
      "p50": 46.0,
      "p95": 46.0,
      "max": 46.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
