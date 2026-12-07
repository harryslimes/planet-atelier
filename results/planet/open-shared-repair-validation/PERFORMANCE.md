# Run performance

Status: complete. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 28.99s. Output: 1,641 tokens; input: 16,807 tokens.

Aggregate output: **56.60 tok/s end to end**, 179.18 tok/s during HTTP-active intervals.

Requests: 1 attempted, 1 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.32.

Successful request latency (seconds): {"count": 1, "mean": 9.158477062999737, "p50": 9.158477062999737, "p95": 9.158477062999737, "max": 9.158477062999737}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| shared-code-review | 9.16 | 1641 | 179.18 | 1 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 29,
    "memory_used_mib": {
      "count": 29,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 29,
      "mean": 30.344827586206897,
      "p50": 0.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 29,
      "mean": 22.862068965517242,
      "p50": 0.0,
      "p95": 89.0,
      "max": 89.0
    },
    "power_watts": {
      "count": 29,
      "mean": 153.94034482758622,
      "p50": 42.46,
      "p95": 479.28799999999995,
      "max": 480.42
    },
    "temperature_c": {
      "count": 29,
      "mean": 55.0,
      "p50": 53.0,
      "p95": 63.0,
      "max": 63.0
    }
  }
}

## Validation and review events

{
  "request_started": 1,
  "request_finished": 1,
  "shared_code_commit": 1,
  "browser_inspection": 4
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
