# Eight-agent context capacity

Plain decoding; draft model disabled; vision enabled; 1,024-token prefill chunks; retention mode is recorded in each command/ledger; CUDA graphs enabled unless recorded otherwise. Eight distinct long documents and one real planet screenshot per request, submitted together. Output is capped at 1,024 tokens to exercise sustained decode; the longer prose continuation is intentionally truncated.

| KV | Limit per agent | Actual prompt range | Shared KV | Completed / retrieval passed | Peak active¹ | Peak interval batch² | Seconds | Peak MiB³ |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| nvfp4 | 32,768 | 31,000–31,065 | 262,144 | 8/8 · 8/8 | 8 | 8.00 | 54.9 | 27952 |
| nvfp4 | 65,536 | 63,708–63,886 | 524,288 | 8/8 · 8/8 | 8 | 8.00 | 123.7 | 32048 |
| int8 | 32,768 | 30,999–31,064 | 262,144 | 8/8 · 8/8 | 8 | 8.00 | 55.8 | 31728 |

¹ Maximum engine-reported running requests from one-second scheduler samples. Client overlap alone does not qualify.
² Maximum interval average of actual decode batch rows. A value of eight establishes a measured interval decoding all eight together.
³ GPU memory sampled approximately twice per second during requests; startup/transient peaks may be missed.

The retrieval receipt checks exact random markers near the beginning, middle and end. This is a synthetic smoke test, not a broad quantization or agent-quality evaluation. Actual prompts are below the configured context limit to reserve room for image expansion, instructions and output.

Disabling prefix/checkpoint retention preserves active-lane state capacity but means repeated conversation history must be prefetched again. This is a material throughput tradeoff for long-lived agents. The planet harness uses compact reconstructed contexts, so its routine tasks incur less replay.

The earlier DFlash2 small-context sweep measures a different execution profile and is not used to claim these capacity limits. Interrupted queue-timeout/checkpoint diagnostic runs are excluded.

Allocation/run failure at int8 × 49,152: Model startup failed; see /home/jc230/Projects_WSL2/5090-inference-engine/results/planet/plain-active8/int8-49152/server.log
`2026-09-25 00:14:24.568  ERROR startup failed | finalizing target | 3.34 ms`
`2026-09-25 00:14:24.677  FATAL server failed during startup | requested Engine runtime reservation requires 15509504257 bytes, but only 12693012480 bytes are available for runtime capacity`

Allocation/run failure at int8 × 57,344: Model startup failed; see /home/jc230/Projects_WSL2/5090-inference-engine/results/planet/plain-active8/int8-57344/server.log
`2026-09-25 00:14:18.776  ERROR startup failed | finalizing target | 5.17 ms`
`2026-09-25 00:14:18.900  FATAL server failed during startup | requested Engine runtime reservation requires 17724100865 bytes, but only 12693012480 bytes are available for runtime capacity`

Allocation/run failure at int8 × 65,536: Model startup failed; see /home/jc230/Projects_WSL2/5090-inference-engine/results/planet/plain-active8/int8-65536/server.log
`2026-09-25 00:14:12.971  ERROR startup failed | finalizing target | 3.69 ms`
`2026-09-25 00:14:13.087  FATAL server failed during startup | requested Engine runtime reservation requires 19938697473 bytes, but only 12693012480 bytes are available for runtime capacity`

Live profile: eight agents, 65,536 context limit each, nvfp4 KV, draft model absent. The prior service command is saved in `original-service.json`.

Planet showcase: 54/54 regions, 51 visual reviews, 67,656 surface voxels, 233.7 seconds. Mean/max prompt tokens 2392/3155. Larger context is available to agents without forcing unnecessary material into each region task.
