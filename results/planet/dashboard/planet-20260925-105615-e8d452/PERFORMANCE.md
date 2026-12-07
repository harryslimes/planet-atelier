# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 261.07s. Output: 48,000 tokens; input: 4,988 tokens.

Aggregate output: **183.86 tok/s end to end**, 183.86 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 1.00.

Successful request latency (seconds): {"count": 4, "mean": 65.26638398048817, "p50": 64.39539724048518, "p95": 67.47851896882348, "max": 68.01330304297153}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 261.07 | 48000 | 183.86 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 253,
    "memory_used_mib": {
      "count": 253,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 253,
      "mean": 98.52173913043478,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 253,
      "mean": 87.30434782608695,
      "p50": 88.0,
      "p95": 88.0,
      "max": 88.0
    },
    "power_watts": {
      "count": 253,
      "mean": 497.1301581027668,
      "p50": 501.92,
      "p95": 506.238,
      "max": 507.36
    },
    "temperature_c": {
      "count": 253,
      "mean": 73.06719367588933,
      "p50": 74.0,
      "p95": 77.0,
      "max": 77.0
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
