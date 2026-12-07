# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 70.72s. Output: 15,820 tokens; input: 18,014 tokens.

Aggregate output: **223.70 tok/s end to end**, 228.97 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.98.

Successful request latency (seconds): {"count": 4, "mean": 17.27298678549414, "p50": 17.26001206849469, "p95": 18.55116077749699, "max": 18.637222810997628}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 69.95 | 15820 | 226.17 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 69,
    "memory_used_mib": {
      "count": 69,
      "mean": 32145.0,
      "p50": 32145.0,
      "p95": 32145.0,
      "max": 32145.0
    },
    "gpu_util_percent": {
      "count": 69,
      "mean": 94.66666666666667,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 69,
      "mean": 83.81159420289855,
      "p50": 89.0,
      "p95": 90.0,
      "max": 90.0
    },
    "power_watts": {
      "count": 69,
      "mean": 469.1014492753623,
      "p50": 483.23,
      "p95": 493.942,
      "max": 495.91
    },
    "temperature_c": {
      "count": 69,
      "mean": 63.01449275362319,
      "p50": 65.0,
      "p95": 71.0,
      "max": 72.0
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
