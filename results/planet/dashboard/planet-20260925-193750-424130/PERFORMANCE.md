# Run performance

Status: failed. Model: qwen3.8-27b-swift. Seed: 17.

Wall time: 46.76s. Output: 10,521 tokens; input: 18,999 tokens.

Aggregate output: **224.99 tok/s end to end**, 228.88 tok/s during HTTP-active intervals.

Requests: 4 attempted, 4 successful, 0 failed. Peak concurrency: 1; wall-weighted mean: 0.98.

Successful request latency (seconds): {"count": 4, "mean": 11.492073760004132, "p50": 11.11711500902311, "p95": 12.42961507080472, "max": 12.660377394000534}.

## Phases

| Phase | HTTP span (s) | Output tokens | Output tok/s over span | Requests |

|---|---:|---:|---:|---:|

| workspace-plan | 46.47 | 10521 | 226.40 | 4 |

## GPU

{
  "0": {
    "name": "NVIDIA GeForce RTX 5090",
    "samples": 46,
    "memory_used_mib": {
      "count": 46,
      "mean": 32172.0,
      "p50": 32172.0,
      "p95": 32172.0,
      "max": 32172.0
    },
    "gpu_util_percent": {
      "count": 46,
      "mean": 96.82608695652173,
      "p50": 99.0,
      "p95": 99.0,
      "max": 99.0
    },
    "memory_util_percent": {
      "count": 46,
      "mean": 70.02173913043478,
      "p50": 75.0,
      "p95": 75.0,
      "max": 75.0
    },
    "power_watts": {
      "count": 46,
      "mean": 466.4630434782609,
      "p50": 485.26,
      "p95": 494.84000000000003,
      "max": 496.11
    },
    "temperature_c": {
      "count": 46,
      "mean": 64.91304347826087,
      "p50": 65.5,
      "p95": 70.75,
      "max": 71.0
    }
  }
}

## Validation and review events

{
  "foundation_accepted": 1,
  "request_started": 4,
  "request_finished": 4,
  "geography_plan_rejected": 4
}

## Measurement limits

Non-streaming HTTP requests: latency includes queueing, prefill, decoding and transport. Request-active throughput divides tokens by union of HTTP intervals; it is NOT pure decode throughput. TTFT, inter-token latency and speculative acceptance are not measured. GPU samples cover the whole device, including other processes.

Source hashes, configuration, request archives and raw GPU samples accompany this report. Resumed runs report this invocation separately; do not compare cumulative legacy metrics with this wall time.
