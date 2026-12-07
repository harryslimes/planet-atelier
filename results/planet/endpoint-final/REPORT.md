# Eight-agent context capacity

Plain decoding; draft model disabled; vision enabled; 1,024-token prefill chunks; retention mode is recorded in each command/ledger; CUDA graphs enabled unless recorded otherwise. Eight distinct long documents and one real planet screenshot per request, submitted together. Output is capped at 1,024 tokens to exercise sustained decode; the longer prose continuation is intentionally truncated.

| KV | Limit per agent | Actual prompt range | Shared KV | Completed / retrieval passed | Peak active¹ | Peak interval batch² | Seconds | Peak MiB³ |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| nvfp4 | 65,536 | 63,708–63,886 | 524,288 | 8/8 · 8/8 | 7 | 7.00 | 131.8 | 32004 |

¹ Maximum engine-reported running requests from one-second scheduler samples. Client overlap alone does not qualify.
² Maximum interval average of actual decode batch rows. A value of eight establishes a measured interval decoding all eight together.
³ GPU memory sampled approximately twice per second during requests; startup/transient peaks may be missed.

The retrieval receipt checks exact random markers near the beginning, middle and end. This is a synthetic smoke test, not a broad quantization or agent-quality evaluation. Actual prompts are below the configured context limit to reserve room for image expansion, instructions and output.

Disabling prefix/checkpoint retention preserves active-lane state capacity but means repeated conversation history must be prefetched again. This is a material throughput tradeoff for long-lived agents. The planet harness uses compact reconstructed contexts, so its routine tasks incur less replay.

The earlier DFlash2 small-context sweep measures a different execution profile and is not used to claim these capacity limits. Interrupted queue-timeout/checkpoint diagnostic runs are excluded.

Endpoint reuse at 65,536: 8/8 follow-ups passed in 20.70s; cached tokens per agent: [64731, 64749, 64741, 64799, 64909, 64825, 64797, 64799].
