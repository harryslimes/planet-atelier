# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 1409.

Wall time: 67.54s. Output: 15,651 tokens; input: 16,633 tokens.

Aggregate output: **231.74 tok/s end to end**, 231.78 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 1.00.

Successful request latency (seconds): {"count": 4, "mean": 16.88140651550202, "p50": 16.266718758502975, "p95": 18.39002933740121, "max": 18.762586033000844}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 67.53 | 15651 | 231.77 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 66,
    "memory_used_mib": {
      "count": 66,
      "mean": 32147.0,
      "p50": 32147.0,
      "p95": 32147.0,
      "max": 32147.0
    },
    "gpu_util_percent": {
      "count": 66,
      "mean": 97.31818181818181,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 66,
      "mean": 85.04545454545455,
      "p50": 88.0,
      "p95": 88.0,
      "max": 88.0
    },
    "power_watts": {
      "count": 66,
      "mean": 477.1318181818182,
      "p50": 485.68,
      "p95": 495.5875,
      "max": 496.38
    },
    "temperature_c": {
      "count": 66,
      "mean": 63.803030303030305,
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
