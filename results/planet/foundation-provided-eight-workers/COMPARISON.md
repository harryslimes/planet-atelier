# Foundation development runs: two vs eight workers

Same original prompt, seed 17, radius 48, provided foundation, reasoning disabled, 180,000-token budget and 600-second limit. Maximum assignments changed from 2 to 8. The later run also uses corrected four-direction base inspection and updated harness metadata. This is not a controlled concurrency speed benchmark: generated programs, token counts and repair work differ.

| Metric | Two workers | Eight workers |
|---|---:|---:|
| Wall seconds | 218.78 | 121.67 |
| Peak active requests | 2.00 | 8.00 |
| Completion tokens | 39421.00 | 17229.00 |
| Output tokens / total wall second | 180.18 | 141.60 |
| Output tokens / request-active second | 225.79 | 252.04 |

Request-active throughput includes prefill, queueing and transport. Neither rate is pure decode throughput. Quality reports are model self-assessments; complete means the build completed, not that all visual requirements were met.
